"""
FlashFS Recovery Lab API Routes.
Provides endpoints for creating checkpoints, simulating crash points,
replaying committed records, and verifying index integrity.
"""

from flask import Blueprint, request, jsonify
from engine_service import engine
from database.repositories import CheckpointRepository, RecoveryEventRepository

recovery_bp = Blueprint("recovery", __name__, url_prefix="/api/recovery")


@recovery_bp.route("/checkpoints", methods=["POST"])
def create_checkpoint():
    """Takes a consistent checkpoint snapshot of the index."""
    curr_seq = engine.global_seq
    active_seg = engine.segment_manager.active_segment_id
    active_slot = engine.segment_manager.get_active_segment().occupied_slots

    cp = engine.recovery_manager.create_checkpoint(
        seq_num=curr_seq,
        active_seg_id=active_seg,
        active_slot=active_slot,
        index_state=engine.latest_version_index,
    )

    # Persist checkpoint to DB
    CheckpointRepository.save_checkpoint(
        checkpoint_id=cp.checkpoint_id,
        seq_num=cp.seq_num,
        active_seg=cp.active_segment_id,
        active_slot=cp.active_slot_num,
        index_snapshot=cp.index_snapshot,
        checksum=cp.checksum,
        created_at=cp.timestamp,
    )

    return jsonify({
        "success": True,
        "message": f"Checkpoint {cp.checkpoint_id} created at seq {cp.seq_num} with {len(cp.index_snapshot)} file entries.",
        "checkpoint": cp.to_dict(),
    }), 201


@recovery_bp.route("/checkpoints", methods=["GET"])
def list_checkpoints():
    """Retrieves all saved checkpoints."""
    cps = [cp.to_dict() for cp in engine.recovery_manager.checkpoints]
    return jsonify({
        "success": True,
        "count": len(cps),
        "checkpoints": cps,
    })


@recovery_bp.route("/simulate", methods=["POST"])
def simulate_recovery():
    """
    Simulates crash-recovery:
    1. Selects crash sequence point.
    2. Identifies latest valid checkpoint prior to crash point.
    3. Replays log records forward from checkpoint.
    4. Validates checksums, discards torn writes.
    5. Reconstructs authoritative latest-version index.
    """
    data = request.get_json(silent=True) or {}
    max_seq = engine.global_seq

    crash_seq_param = data.get("crash_seq")
    if crash_seq_param is not None and int(crash_seq_param) >= 0:
        crash_seq = min(max_seq, int(crash_seq_param))
    else:
        crash_seq = max_seq

    simulate_torn = bool(data.get("simulate_torn_write", False))

    report, recovered_index = engine.recovery_manager.simulate_crash_and_recovery(
        crash_seq=crash_seq,
        log_history=engine.log_history,
        segment_count=engine.segment_manager.segment_count,
        slots_per_segment=engine.segment_manager.slots_per_segment,
        simulate_torn_write=simulate_torn,
    )

    # Persist recovery event to DB
    RecoveryEventRepository.record_recovery(report.to_dict())

    return jsonify({
        "success": True,
        "report": report.to_dict(),
    })


@recovery_bp.route("/history", methods=["GET"])
def recovery_history():
    """Retrieves past simulated recovery reports."""
    reports = [r.to_dict() for r in engine.recovery_manager.recovery_history]
    return jsonify({
        "success": True,
        "count": len(reports),
        "recoveries": reports,
    })
