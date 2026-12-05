"""
FlashFS Segment Management API Routes.
Provides endpoints for inspecting disk layout, slot occupancy,
triggering garbage collection / segment cleaning, and formatting the disk.
"""

from flask import Blueprint, request, jsonify
from engine_service import engine
from simulation.cleaner import CleaningPolicy
from database.repositories import SegmentRepository, CleaningEventRepository, LogRecordRepository

segments_bp = Blueprint("segments", __name__, url_prefix="/api/segments")


@segments_bp.route("", methods=["GET"])
def get_segments():
    """Returns disk layout with full segment and slot visualization data."""
    sm = engine.segment_manager
    segments_data = [s.to_dict() for s in sm.segments]

    return jsonify({
        "success": True,
        "segment_count": sm.segment_count,
        "slots_per_segment": sm.slots_per_segment,
        "slot_capacity_bytes": sm.slot_capacity_bytes,
        "active_segment_id": sm.active_segment_id,
        "total_capacity_bytes": sm.total_capacity_bytes,
        "total_valid_bytes": sm.total_valid_bytes,
        "total_obsolete_bytes": sm.total_obsolete_bytes,
        "total_free_bytes": sm.total_free_bytes,
        "overall_utilization": round(sm.overall_utilization, 4),
        "total_erase_events": sm.total_erase_events,
        "segments": segments_data,
    })


@segments_bp.route("/clean", methods=["POST"])
def clean_segment():
    """Executes a garbage collection / segment cleaning pass."""
    data = request.get_json(silent=True) or {}
    policy_str = data.get("policy", "GREEDY").upper()
    manual_victim_id = data.get("victim_id")

    try:
        policy = CleaningPolicy(policy_str)
    except ValueError:
        return jsonify({"success": False, "error": f"Invalid policy '{policy_str}'. Choose GREEDY, FIFO, or COST_BENEFIT."}), 400

    if manual_victim_id is not None:
        try:
            manual_victim_id = int(manual_victim_id)
        except ValueError:
            return jsonify({"success": False, "error": "victim_id must be an integer."}), 400

    result = engine.cleaner.clean(engine, policy=policy, manual_victim_id=manual_victim_id)

    # Sync updated segments and clean records to DB
    for s in engine.segment_manager.segments:
        SegmentRepository.sync_segment(s)

    # Persist cleaning event
    CleaningEventRepository.record_event(
        event_id=result.event_id,
        victim_segment_id=result.victim_segment_id,
        policy=result.policy.value,
        valid_copied=result.valid_records_copied,
        bytes_copied=result.bytes_copied,
        reclaimed_bytes=result.obsolete_bytes_reclaimed,
        dest_segments=result.destination_segments,
        reclaimed_id=result.reclaimed_segment_id,
        outcome="SUCCESS" if result.success else "FAILED",
        timestamp=result.timestamp,
    )

    status_code = 200 if result.success else 400
    return jsonify({
        "success": result.success,
        "cleaning_result": result.to_dict(),
    }), status_code


@segments_bp.route("/format", methods=["POST"])
def format_disk():
    """Formats the simulated flash disk with configurable parameters."""
    data = request.get_json(silent=True) or {}
    segment_count = data.get("segment_count")
    slots_per_segment = data.get("slots_per_segment")

    if segment_count is not None:
        segment_count = max(4, min(32, int(segment_count)))
    if slots_per_segment is not None:
        slots_per_segment = max(4, min(32, int(slots_per_segment)))

    engine.format_disk(segment_count=segment_count, slots_per_segment=slots_per_segment)

    # Sync cleared segments to DB
    for s in engine.segment_manager.segments:
        SegmentRepository.sync_segment(s)

    return jsonify({
        "success": True,
        "message": f"Disk formatted successfully: {engine.segment_manager.segment_count} segments with {engine.segment_manager.slots_per_segment} slots each.",
        "segment_count": engine.segment_manager.segment_count,
        "slots_per_segment": engine.segment_manager.slots_per_segment,
    })
