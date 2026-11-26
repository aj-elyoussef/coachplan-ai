"""CoachPlan AI: a Flask app that asks Claude to draft coaching session plans."""
import os

from dotenv import load_dotenv
from flask import Flask

from .routes import bp


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        ANTHROPIC_API_KEY=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        CLAUDE_MODEL=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"),
        RATE_LIMIT_PER_MINUTE=int(os.getenv("RATE_LIMIT_PER_MINUTE", "5")),
        MAX_CONTENT_LENGTH=10 * 1024,  # reject request bodies over 10 KB
    )
    if config:
        app.config.update(config)

    app.register_blueprint(bp)

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    return app
