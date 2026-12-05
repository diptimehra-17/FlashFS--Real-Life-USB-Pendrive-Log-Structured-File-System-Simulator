"""
FlashFS Log Explorer API Routes.
Provides searchable, paginated access to the append-only record log,
validity explanations, and the active latest-version index.
"""

from flask import Blueprint, request, jsonify
from engine_service import engine

logs_bp = Blueprint("logs", __name__, url_prefix="/api/log-records")


@logs_bp.route("", methods=["GET"])
def get_log_records():
    """Returns paginated, searchable append-only records and the latest-version index."""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 20))
    filename_filter = request.args.get("filename", "")
    type_filter = request.args.get("type", "")
    validity_filter = request.args.get("validity", "")

    segment_param = request.args.get("segment")
    segment_filter = int(segment_param) if segment_param is not None and segment_param != "" else None

    result = engine.get_log_records(
        page=page,
        page_size=page_size,
        filename_filter=filename_filter,
        segment_filter=segment_filter,
        type_filter=type_filter,
        validity_filter=validity_filter,
    )

    # Attach current latest-version index for educational comparison
    result["latest_version_index"] = engine.latest_version_index

    return jsonify({
        "success": True,
        **result,
    })
