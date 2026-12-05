"""
Unit tests for FlashFS records, file operations, and latest-version indexing.
"""

import pytest
from simulation.records import LogRecord, RecordType, RecordValidity
from simulation.engine import LFSEngine


def test_record_checksum_and_integrity():
    """Verifies that record checksum matches content and catches corruption."""
    rec = LogRecord(
        record_id="rec_01",
        seq_num=1,
        logical_op_id="op_01",
        file_id="file_01",
        file_path="/test.txt",
        version=1,
        record_type=RecordType.CREATE,
        payload_size=12,
        content="Hello FlashFS",
    )
    assert rec.verify_integrity() is True
    assert rec.checksum != ""
    assert rec.total_size == 12 + 64

    # Simulate bit-rot or tampered content
    rec.content = "Corrupted Payload"
    assert rec.verify_integrity() is False


def test_create_and_read_file(fresh_engine: LFSEngine):
    """Tests file creation, sequential slot allocation, and reading."""
    res = fresh_engine.create_file(file_path="/docs/intro.md", content="# Flash Storage", file_type="md")

    assert res["file_id"] in fresh_engine.latest_version_index
    assert res["current_version"] == 1
    assert res["segment_id"] == 0
    assert res["slot_num"] == 0
    assert res["status"] == "ACTIVE"

    # Read file
    read_data = fresh_engine.read_file(res["file_id"])
    assert read_data["content"] == "# Flash Storage"
    assert read_data["file_path"] == "/docs/intro.md"

    # Also readable by path
    read_by_path = fresh_engine.read_file("/docs/intro.md")
    assert read_by_path["content"] == "# Flash Storage"


def test_duplicate_file_creation_rejected(fresh_engine: LFSEngine):
    """Ensures duplicate active path cannot be created without updating."""
    fresh_engine.create_file("/app/config.json", '{"debug": true}')
    with pytest.raises(ValueError, match="already exists"):
        fresh_engine.create_file("/app/config.json", '{"debug": false}')


def test_update_file_appends_and_invalidates(fresh_engine: LFSEngine):
    """Verifies LFS out-of-place update: appends new record, marks previous obsolete."""
    created = fresh_engine.create_file("/notes.txt", "v1 content")
    file_id = created["file_id"]
    rec1_id = created["record_id"]

    # Update file
    updated = fresh_engine.update_file(file_id, "v2 updated content")
    assert updated["current_version"] == 2
    assert updated["slot_num"] == 1
    assert updated["record_id"] != rec1_id

    # Check log history: rec1 should be marked OBSOLETE
    rec1 = next(r for r in fresh_engine.log_history if r.record_id == rec1_id)
    assert rec1.validity == RecordValidity.OBSOLETE
    assert "Superseded by v2" in rec1.invalidation_reason

    # Latest record in log is VALID
    rec2 = next(r for r in fresh_engine.log_history if r.record_id == updated["record_id"])
    assert rec2.validity == RecordValidity.VALID
    assert rec2.version == 2

    # Reading file returns v2 content
    read_data = fresh_engine.read_file(file_id)
    assert read_data["content"] == "v2 updated content"


def test_delete_appends_tombstone(fresh_engine: LFSEngine):
    """Verifies deletion appends a tombstone and removes file from active list."""
    created = fresh_engine.create_file("/temp.log", "log lines")
    file_id = created["file_id"]

    del_res = fresh_engine.delete_file(file_id)
    assert del_res["status"] == "DELETED"

    # Should disappear from active file list
    active_files = fresh_engine.list_active_files()
    assert all(f["file_id"] != file_id for f in active_files)

    # Reading should raise KeyError
    with pytest.raises(KeyError):
        fresh_engine.read_file(file_id)

    # Historical record should be preserved in log
    tombstone = fresh_engine.log_history[-1]
    assert tombstone.record_type == RecordType.DELETE
    assert tombstone.validity == RecordValidity.OBSOLETE


def test_restore_version_creates_new_append(fresh_engine: LFSEngine):
    """Verifies restoring a version appends a new record with historical content."""
    f = fresh_engine.create_file("/doc.txt", "Initial revision")
    file_id = f["file_id"]

    fresh_engine.update_file(file_id, "Second revision")
    fresh_engine.update_file(file_id, "Third revision")

    # Restore version 1
    restored = fresh_engine.restore_version(file_id, target_version=1)
    assert restored["current_version"] == 4  # Appended as new version 4

    read_data = fresh_engine.read_file(file_id)
    assert read_data["content"] == "Initial revision"
