# CoachPlan AI

A full-stack AI web application: a **Python/Flask** backend that wraps a **Claude** model, with a clean, responsive web interface. A coach describes a session and gets back a timed draft with a warm-up, main session, cool-down, coaching cues and safety notes.

![CoachPlan AI running in demo mode](docs/screenshot.png)

*Screenshot: demo mode, which shows a fixed sample template, not AI output.*

## Features

- Structured AI output: the model returns JSON, which the server checks before displaying it
- Warning when block times do not add up to the requested duration
- Server-side input validation and a 10 KB request limit
- API key stays on the server; model text is rendered as plain text, with a Content Security Policy
- Basic per-address rate limiting and clear error messages
- Demo mode that runs without an API key
- Copy as text, print or save as PDF
- Offline automated tests and a GitHub Actions workflow

## How it works

```
Browser (HTML/CSS/JS)
   |  POST /api/plan
Flask: validate input -> rate limit (AI mode) -> call Claude -> check reply
   |  JSON
Browser renders the plan
```

| File | Purpose |
|---|---|
| `app.py` | Entry point |
| `coachplan/__init__.py` | App setup, settings, security headers |
| `coachplan/routes.py` | Web page and API routes |
| `coachplan/validation.py` | Input rules |
| `coachplan/ai.py` | Prompt, Claude API call, reply checks, demo template |
| `coachplan/ratelimit.py` | Rate limiter |
| `coachplan/templates/`, `coachplan/static/` | Web interface |
| `tests/test_app.py` | Tests |

## Quick start

Needs Python 3.10 or later.

```bash
git clone https://github.com/YOUR-USERNAME/coachplan-ai.git
cd coachplan-ai
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows: copy .env.example .env
python app.py
```

Open http://127.0.0.1:5000.

### Turn on AI mode

Create an API key in the Claude Console, add it to `.env` as `ANTHROPIC_API_KEY`, and restart. API use is billed separately from a Claude.ai subscription. **Never commit `.env`.**

| Setting | Default | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | blank | Blank means demo mode |
| `CLAUDE_MODEL` | `claude-haiku-5-5` | Claude model ID |
| `RATE_LIMIT_PER_MINUTE` | `5` | AI requests per address per minute |

## API

`GET /api/health` returns `{"status": "ok", "mode": "demo"}` (or `"ai"`).

`POST /api/plan`

```json
{"activity": "Netball", "level": "beginner", "duration": 45,
 "goal": "Passing accuracy", "equipment": "Balls, cones", "notes": ""}
```

A success returns `plan`, `mode` and `warnings`. An error returns `error` with status `400` (bad input), `413` (request too large, which may also surface as `400`), `429` (rate limit) or `502` (AI problem).

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The Claude API is mocked, so tests need no key and cost nothing. They check the app's logic, not the quality of AI-written plans.

## Deploying a live demo (optional)

On a Linux Python web host, use:

- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`

The safest public demo has **no API key** (demo mode). If you add a key, anyone with the link can use your credit. Set a spend limit and add authentication first. The built-in limiter is only a basic guard: it resets on restart, is not shared between worker processes, never discards old address entries, and behind a proxy may treat all visitors as one address.

## Limitations and responsible use

- AI plans can be wrong or unsuitable. A qualified coach must review each one.
- It is not medical advice or a rehabilitation tool.
- In AI mode, form entries are sent to the Claude API. Do not enter names or private health details.
- The app has no accounts or database and does not save plans.

## How this was built

Built with AI assistance from Claude (Anthropic), which generated the initial code, tests and documentation.

## Licence

MIT. See [LICENSE](LICENSE).
