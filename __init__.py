"""
FlashFS Routes Package.
Registers and exposes all API blueprints and root health check.
"""

from flask import Blueprint, jsonify
from .files import files_bp
from .segments import segments_bp
from .logs import logs_bp
from .workloads import workloads_bp
from .metrics import metrics_bp
from .recovery import recovery_bp
from .diagnostics import diagnostics_bp

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint for API and engine readiness."""
    return jsonify({
        "status": "HEALTHY",
        "system": "FlashFS Simulator",
        "version": "2.0.0",
        "author": "FlashFS Research Team",
    })


def register_routes(app):
    """Registers all blueprints to the Flask application instance."""
    app.register_blueprint(api_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(segments_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(workloads_bp)
    app.register_blueprint(metrics_bp)
    app.register_blueprint(recovery_bp)
    app.register_blueprint(diagnostics_bp)
