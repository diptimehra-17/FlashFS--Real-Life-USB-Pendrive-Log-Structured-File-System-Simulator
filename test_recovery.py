"""
Unit tests for crash recovery, checkpointing, and log replay.
"""

from simulation.engine import LFSEngine


def test_checkpoint_and_crash_recovery(fresh_engine: LFSEngine):
    """Verifies checkpointing and roll-forward replay restores consistent index."""
    # Step 1: Create 2 files
    f1 = fresh_engine.create_file("/app/server.py", "server code")
    f2 = fresh_engine.create_file("/app/config.json", '{"port": 8080}')

    # Step 2: Take checkpoint at seq 2
    cp = fresh_engine.recovery_manager.create_checkpoint(
        seq_num=fresh_engine.global_seq,
        active_seg_id=fresh_engine.segment_manager.active_segment_id,
        active_slot=fresh_engine.segment_manager.get_active_segment().occupied_slots,
        index_state=fresh_engine.latest_version_index,
    )
    assert cp.verify_integrity() is True

    # Step 3: Perform more operations after checkpoint
    fresh_engine.update_file(f1["file_id"], "server code v2 updated")
    f3 = fresh_engine.create_file("/app/router.py", "router code")
    crash_seq = fresh_engine.global_seq

    # Step 4: Simulate crash and recovery at crash_seq
    report, recovered_index = fresh_engine.recovery_manager.simulate_crash_and_recovery(
        crash_seq=crash_seq,
        log_history=fresh_engine.log_history,
        segment_count=fresh_engine.segment_manager.segment_count,
        slots_per_segment=fresh_engine.segment_manager.slots_per_segment,
    )

    assert report.checkpoint_id_used == cp.checkpoint_id
    assert report.checkpoint_seq == cp.seq_num
    assert report.records_replayed == 2  # The 2 operations after checkpoint
    assert report.active_files_recovered == 3
    assert report.integrity_verified is True

    # Verify recovered index contains updated version for f1
    assert recovered_index[f1["file_id"]]["current_version"] == 2
    assert f3["file_id"] in recovered_index


def test_recovery_discards_torn_write(fresh_engine: LFSEngine):
    """Verifies that an uncommitted or corrupted torn write at crash is discarded."""
    f1 = fresh_engine.create_file("/data1.txt", "valid data 1")
    f2 = fresh_engine.create_file("/data2.txt", "valid data 2")

    crash_seq = fresh_engine.global_seq

    report, recovered_index = fresh_engine.recovery_manager.simulate_crash_and_recovery(
        crash_seq=crash_seq,
        log_history=fresh_engine.log_history,
        segment_count=fresh_engine.segment_manager.segment_count,
        slots_per_segment=fresh_engine.segment_manager.slots_per_segment,
        simulate_torn_write=True,
    )

    assert report.torn_records_discarded == 1
    # Only f1 should be recovered; f2 was the torn write
    assert f1["file_id"] in recovered_index
    assert f2["file_id"] not in recovered_index
