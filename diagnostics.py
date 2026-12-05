"""
FlashFS Diagnostics and Database Explorer API Routes.
Provides database health checks, live table record counts, schema diagnostics,
and integrity verification without exposing passwords or unrestricted raw execution.
"""

from flask import Blueprint, jsonify
from database.connection import db

diagnostics_bp = Blueprint("diagnostics", __name__, url_prefix="/api/diagnostics")


@diagnostics_bp.route("/database", methods=["GET"])
def get_database_status():
    """Returns database status, connection pool info, table row counts, and health."""
    status = db.get_db_status()
    return jsonify({
        "success": True,
        "diagnostics": status,
    })


@diagnostics_bp.route("/test-connection", methods=["POST"])
def test_connection():
    """Retests database connection and updates diagnostics."""
    db._check_and_init_db()
    status = db.get_db_status()
    return jsonify({
        "success": status["is_connected"],
        "diagnostics": status,
    })
