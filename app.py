"""
FlashFS Flask Application Entry Point.
An Advanced Log-Structured File System Simulator for Flash Storage.
"""

from flask import Flask, render_template
from config import Config
from routes import register_routes


def create_app() -> Flask:
    """Creates and configures the Flask application instance."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(Config)

    # Register API blueprints
    register_routes(app)

    # Root route serves the single-page application UI
    @app.route("/")
    def index():
        return render_template("index.html")

    return app


app = create_app()

if __name__ == "__main__":
    print(f"[*] Starting FlashFS on http://127.0.0.1:{Config.PORT}")
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG, use_reloader=False)
