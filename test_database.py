"""
Tests for database connection manager, transactional safety, and schema integrity.
"""

from database.connection import db
from database.repositories import (
    FileRepository,
    LogRecordRepository,
    SegmentRepository,
    WorkloadRunRepository,
    CheckpointRepository,
)
from simulation.records import LogRecord, RecordType, RecordValidity
from simulation.segments import Segment


def test_database_manager_status():
    """Verifies that database connection status and table counts are reported."""
    status = db.get_db_status()
    assert status["is_connected"] is True
    assert status["db_type"] in ("POSTGRESQL", "SQLITE_FALLBACK")
    assert "files" in status["table_counts"]
    assert "log_records" in status["table_counts"]


def test_file_repository_crud():
    """Tests file saving and version appending in the database layer."""
    file_id = "test_file_db_01"
    file_entry = {
        "file_id": file_id,
        "file_path": "/test/db_file.txt",
        "file_type": "txt",
        "created_at": "2026-10-29T10:00:00Z",
        "current_version": 1,
        "payload_size": 25,
        "status": "ACTIVE",
        "last_modified": "2026-10-29T10:00:00Z",
    }
    FileRepository.save_file(file_entry)

    # Verify retrieval
    files = FileRepository.list_files(active_only=True)
    assert any(f["file_id"] == file_id for f in files)

    # Add version
    FileRepository.add_version({
        "version": 1,
        "record_id": "rec_001",
        "segment_id": 0,
        "slot_num": 0,
        "payload_size": 25,
        "timestamp": "2026-10-29T10:00:00Z",
        "checksum": "abc12345",
        "record_type": "CREATE",
    }, file_id=file_id)

    versions = FileRepository.get_file_versions(file_id)
    assert len(versions) >= 1
    assert versions[0]["version_number"] == 1

    # Mark deleted
    FileRepository.mark_deleted(file_id, "2026-10-29T10:05:00Z")
    active_after = FileRepository.list_files(active_only=True)
    assert not any(f["file_id"] == file_id for f in active_after)


def test_log_record_repository_persistence():
    """Tests writing and reading log records via repository."""
    rec = LogRecord(
        record_id="rec_db_test_99",
        seq_num=9999,
        logical_op_id="op_db_99",
        file_id="file_db_99",
        file_path="/db/test.bin",
        version=1,
        record_type=RecordType.CREATE,
        payload_size=50,
        metadata_size=64,
        segment_id=2,
        slot_num=3,
        validity=RecordValidity.VALID,
        content="Database test binary content",
    )
    LogRecordRepository.save_record(rec)

    records = LogRecordRepository.get_records(limit=10)
    assert any(r["record_id"] == "rec_db_test_99" for r in records)

    # Update validity
    LogRecordRepository.update_validity("rec_db_test_99", "OBSOLETE", "Overwritten in test")
    updated_records = LogRecordRepository.get_records(limit=10)
    target = next(r for r in updated_records if r["record_id"] == "rec_db_test_99")
    assert target["validity"] == "OBSOLETE"
