"""
Unit tests for FlashFS segments, capacity exhaustion, and cleaner policies.
"""

import pytest
from simulation.engine import LFSEngine
from simulation.segments import SegmentState
from simulation.cleaner import CleaningPolicy
from simulation.records import RecordType


def test_sequential_slot_allocation_and_head_advance(fresh_engine: LFSEngine):
    """Verifies that records fill slots sequentially and advance to next segment."""
    sm = fresh_engine.segment_manager
    # slots_per_segment is 4
    for i in range(4):
        fresh_engine.create_file(f"/file_{i}.txt", f"data_{i}")

    # Segment 0 should now be full and SEALED
    seg0 = sm.get_segment(0)
    assert seg0.occupied_slots == 4
    assert seg0.state == SegmentState.SEALED

    # 5th file should advance active head to Segment 1
    fresh_engine.create_file("/file_4.txt", "data_4")
    assert sm.active_segment_id == 1
    seg1 = sm.get_segment(1)
    assert seg1.occupied_slots == 1
    assert seg1.state == SegmentState.ACTIVE


def test_cleaner_reclaims_completely_obsolete_segment(fresh_engine: LFSEngine):
    """A segment with only dead/tombstone records can be erased without copying."""
    # Fill segment 0 with 4 files
    f_ids = []
    for i in range(4):
        f = fresh_engine.create_file(f"/temp_{i}.txt", f"temp_{i}")
        f_ids.append(f["file_id"])

    # Now write 4 files into Segment 1
    for i in range(4):
        fresh_engine.create_file(f"/perm_{i}.txt", f"perm_{i}")

    # Delete all 4 files that were in Segment 0 (tombstones will go into Segment 2)
    for fid in f_ids:
        fresh_engine.delete_file(fid)

    seg0 = fresh_engine.segment_manager.get_segment(0)
    assert seg0.valid_record_count == 0  # 100% obsolete!

    # Clean segment 0
    res = fresh_engine.cleaner.clean(fresh_engine, policy=CleaningPolicy.GREEDY, manual_victim_id=0)
    assert res.success is True
    assert res.valid_records_copied == 0  # Zero copy overhead!
    assert res.obsolete_bytes_reclaimed > 0

    # Segment 0 should now be FREE with erase_count == 1
    assert seg0.state == SegmentState.FREE
    assert seg0.erase_count == 1
    assert seg0.occupied_slots == 0


def test_cleaner_relocates_live_records_and_updates_index(fresh_engine: LFSEngine):
    """Verifies that surviving live records in victim are relocated and index updated."""
    # Create 4 files in Segment 0
    f1 = fresh_engine.create_file("/hot.txt", "initial hot")
    f2 = fresh_engine.create_file("/cold1.txt", "surviving cold 1")
    f3 = fresh_engine.create_file("/cold2.txt", "surviving cold 2")
    f4 = fresh_engine.create_file("/dead.txt", "to be deleted")

    # In Segment 1, update hot file and delete dead file
    fresh_engine.update_file(f1["file_id"], "updated hot v2")
    fresh_engine.delete_file(f4["file_id"])

    # In Segment 0:
    # f1 is obsolete (superseded)
    # f4 is obsolete (deleted)
    # f2 and f3 are STILL VALID live data
    seg0 = fresh_engine.segment_manager.get_segment(0)
    assert seg0.valid_record_count == 2
    assert seg0.obsolete_record_count == 2

    # Clean Segment 0
    res = fresh_engine.cleaner.clean(fresh_engine, policy=CleaningPolicy.GREEDY, manual_victim_id=0)
    assert res.success is True
    assert res.valid_records_copied == 2
    assert seg0.state == SegmentState.FREE
    assert seg0.erase_count == 1

    # Verify that f2 and f3 are still completely intact and readable!
    read_f2 = fresh_engine.read_file(f2["file_id"])
    assert read_f2["content"] == "surviving cold 1"
    # Its location should now be in the new active segment, not segment 0!
    assert read_f2["segment_id"] != 0

    read_f3 = fresh_engine.read_file(f3["file_id"])
    assert read_f3["content"] == "surviving cold 2"
    assert read_f3["segment_id"] != 0


def test_cost_benefit_cleaning_policy(fresh_engine: LFSEngine):
    """Verifies that cost-benefit policy selects the optimal victim."""
    # Create files to populate segments
    for i in range(4):
        fresh_engine.create_file(f"/s0_{i}.txt", "data")
    for i in range(4):
        fresh_engine.create_file(f"/s1_{i}.txt", "data")

    victim = fresh_engine.cleaner.select_victim(CleaningPolicy.COST_BENEFIT, current_seq=10)
    assert victim is not None
    assert victim.segment_id in (0, 1)
