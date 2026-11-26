"""HTTP routes: one web page and a small JSON API."""
from flask import Blueprint, current_app, jsonify, render_template, request

from . import ai
from .ratelimit import RateLimiter
from .validation import LEVELS, ValidationError, validate_request

bp = Blueprint("main", __name__)


def _mode():
    return "ai" if current_app.config["ANTHROPIC_API_KEY"] else "demo"


@bp.get("/")
def index():
    return render_template("index.html", levels=LEVELS, mode=_mode())


@bp.get("/api/health")
def health():
    return jsonify(status="ok", mode=_mode())


@bp.post("/api/plan")
def create_plan():
    try:
        session = validate_request(request.get_json(silent=True))
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400

    mode = _mode()
    if mode == "demo":
        plan = ai.sample_plan(session)
    else:
        limiter = current_app.extensions.setdefault("limiter", RateLimiter())
        if not limiter.allow(request.remote_addr,
                             current_app.config["RATE_LIMIT_PER_MINUTE"]):
            return jsonify(error="Too many requests. Wait a minute and retry."), 429
        try:
            text = ai.call_claude(session,
                                  current_app.config["ANTHROPIC_API_KEY"],
                                  current_app.config["CLAUDE_MODEL"])
            plan = ai.parse_plan(text)
        except ai.AIError as exc:
            current_app.logger.warning("AI request failed: %s", exc)
            return jsonify(error=str(exc)), 502

    warnings = []
    total = ai.total_minutes(plan)
    if total != session["duration"]:
        warnings.append(f"Block times add up to {total} minutes, "
                        f"not {session['duration']}. Adjust before using.")
    return jsonify(plan=plan, mode=mode, warnings=warnings)
