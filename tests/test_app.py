"""Tests run offline: every call to Claude is replaced with a fake."""
import json
from unittest.mock import Mock, patch

import pytest
import requests

from coachplan import ai, create_app
from coachplan.ratelimit import RateLimiter

SESSION = {"activity": "Netball", "level": "beginner", "duration": 45,
           "goal": "Passing accuracy", "equipment": "Balls", "notes": ""}


def client(key="", limit=5):
    return create_app({"TESTING": True, "ANTHROPIC_API_KEY": key,
                       "RATE_LIMIT_PER_MINUTE": limit}).test_client()


def reply(text, status=200, stop="end_turn"):
    body = {"stop_reason": stop, "content": [
        {"type": "thinking", "thinking": ""}, {"type": "text", "text": text}]}
    return Mock(status_code=status, json=Mock(return_value=body))


def test_page_and_health():
    c = client()
    assert b"Demo mode" in c.get("/").data
    assert c.get("/api/health").get_json() == {"status": "ok", "mode": "demo"}
    assert c.get("/").headers["Content-Security-Policy"] == "default-src 'self'"


@pytest.mark.parametrize("minutes", range(15, 121))
def test_demo_plan_matches_duration(minutes):
    plan = ai.sample_plan({**SESSION, "duration": minutes})
    assert ai.total_minutes(ai.parse_plan(json.dumps(plan))) == minutes


@pytest.mark.parametrize("change", [
    {"activity": " "}, {"goal": 5}, {"level": "expert"}, {"duration": 10},
    {"duration": "45"}, {"duration": True}, {"notes": "x" * 401},
])
def test_invalid_input_is_rejected(change):
    response = client().post("/api/plan", json={**SESSION, **change})
    assert response.status_code == 400


def test_non_json_is_rejected():
    assert client().post("/api/plan", data="hello").status_code == 400


def test_oversized_body_is_rejected():
    response = client().post("/api/plan", json={**SESSION, "notes": "x" * 20000})
    assert response.status_code in (400, 413)


def test_ai_success_and_request_shape():
    text = "```json\n" + json.dumps(ai.sample_plan(SESSION)) + "\n```"
    with patch("coachplan.ai.requests.post", return_value=reply(text)) as post:
        response = client("test-key").post("/api/plan", json=SESSION)
    assert response.status_code == 200
    assert response.get_json()["mode"] == "ai"
    sent = post.call_args.kwargs
    assert sent["headers"]["x-api-key"] == "test-key"
    assert sent["json"]["model"]
    assert json.loads(sent["json"]["messages"][0]["content"]) == SESSION
    assert b"test-key" not in response.data


def test_wrong_total_gives_warning():
    plan = ai.sample_plan({**SESSION, "duration": 30})
    with patch("coachplan.ai.requests.post", return_value=reply(json.dumps(plan))):
        body = client("k").post("/api/plan", json=SESSION).get_json()
    assert "30 minutes, not 45" in body["warnings"][0]


@pytest.mark.parametrize("fake", [
    reply("not json"), reply('{"title": "x"}'), reply("{}", status=401),
    reply("{}", status=500), reply("{}", stop="refusal"),
    reply("{}", stop="max_tokens"),
    Mock(status_code=200, json=Mock(return_value=[])),
])
def test_bad_ai_replies_return_502(fake):
    with patch("coachplan.ai.requests.post", return_value=fake):
        response = client("k").post("/api/plan", json=SESSION)
    assert response.status_code == 502
    assert response.get_json()["error"]


@pytest.mark.parametrize("error", [requests.Timeout, requests.ConnectionError])
def test_network_failures_return_502(error):
    with patch("coachplan.ai.requests.post", side_effect=error):
        assert client("k").post("/api/plan", json=SESSION).status_code == 502


def test_rate_limit():
    c = client("k", limit=1)
    text = json.dumps(ai.sample_plan(SESSION))
    with patch("coachplan.ai.requests.post", return_value=reply(text)) as post:
        assert c.post("/api/plan", json=SESSION).status_code == 200
        assert c.post("/api/plan", json=SESSION).status_code == 429
    assert post.call_count == 1


def test_rate_limit_window_resets():
    now = [0]
    limiter = RateLimiter(clock=lambda: now[0])
    assert limiter.allow("a", 1) and not limiter.allow("a", 1)
    now[0] = 61
    assert limiter.allow("a", 1)
