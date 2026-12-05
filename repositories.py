"""
FlashFS Repositories Module.
Implements the Data Access Object (DAO) layer for files, versions, segments,
append-only log records, workload benchmark runs, cleaning events, and recovery reports.
All queries use strict parameterized SQL and transaction isolation.
"""

import json
from typing import Dict, Any, List, Optional
from .connection import db
from simulation.records import LogRecord, RecordType, RecordValidity
from simulation.segments import Segment


class FileRepository:
    """Persistence operations for active logical files and historical versions."""

    @staticmethod
    def save_file(file_entry: Dict[str, Any]):
        """Inserts or updates a file metadata record."""
        is_del = 1 if file_entry.get("status") == "DELETED" else 0
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO files (file_id, file_path, file_type, created_at, current_version, current_size, is_deleted, last_modified)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (file_id) DO UPDATE SET
                file_path = EXCLUDED.file_path,
                current_version = EXCLUDED.current_version,
                current_size = EXCLUDED.current_size,
                is_deleted = EXCLUDED.is_deleted,
                last_modified = EXCLUDED.last_modified;
            """
            is_del_bool = file_entry.get("status") == "DELETED"
            db.execute_update(sql, (
                file_entry["file_id"],
                file_entry["file_path"],
                file_entry.get("file_type", "txt"),
                file_entry.get("created_at", "NOW()"),
                file_entry["current_version"],
                file_entry.get("payload_size", 0),
                is_del_bool,
                file_entry.get("last_modified", "NOW()"),
            ))
        else:
            sql = """
            INSERT OR REPLACE INTO files (file_id, file_path, file_type, created_at, current_version, current_size, is_deleted, last_modified)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """
            db.execute_update(sql, (
                file_entry["file_id"],
                file_entry["file_path"],
                file_entry.get("file_type", "txt"),
                file_entry.get("created_at", ""),
                file_entry["current_version"],
                file_entry.get("payload_size", 0),
                is_del,
                file_entry.get("last_modified", ""),
            ))

    @staticmethod
    def mark_deleted(file_id: str, timestamp: str):
        """Marks a file as logically deleted."""
        sql = "UPDATE files SET is_deleted = %s, last_modified = %s WHERE file_id = %s;"
        is_del = True if db.db_type == "POSTGRESQL" else 1
        db.execute_update(sql, (is_del, timestamp, file_id))

    @staticmethod
    def add_version(version_entry: Dict[str, Any], file_id: str):
        """Appends a new version entry to file_versions."""
        v_id = f"ver_{file_id}_{version_entry['version']}"
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO file_versions (version_id, file_id, version_number, record_id, segment_id, slot_num, payload_size, created_at, checksum, record_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (file_id, version_number) DO NOTHING;
            """
        else:
            sql = """
            INSERT OR IGNORE INTO file_versions (version_id, file_id, version_number, record_id, segment_id, slot_num, payload_size, created_at, checksum, record_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
        db.execute_update(sql, (
            v_id,
            file_id,
            version_entry["version"],
            version_entry["record_id"],
            version_entry["segment_id"],
            version_entry["slot_num"],
            version_entry["payload_size"],
            version_entry.get("timestamp", ""),
            version_entry.get("checksum", ""),
            version_entry.get("record_type", "UPDATE"),
        ))

    @staticmethod
    def list_files(active_only: bool = True) -> List[Dict[str, Any]]:
        """Retrieves stored files."""
        if active_only:
            cond = "WHERE is_deleted = FALSE" if db.db_type == "POSTGRESQL" else "WHERE is_deleted = 0"
        else:
            cond = ""
        sql = f"SELECT * FROM files {cond} ORDER BY file_path ASC;"
        return db.execute_query(sql)

    @staticmethod
    def get_file_versions(file_id: str) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM file_versions WHERE file_id = %s ORDER BY version_number ASC;"
        return db.execute_query(sql, (file_id,))


class LogRecordRepository:
    """Persistence operations for the append-only record log."""

    @staticmethod
    def save_record(rec: LogRecord):
        """Appends a single log record to persistent storage."""
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO log_records (record_id, seq_num, logical_op_id, file_id, file_path, version,
                record_type, payload_size, metadata_size, total_size, segment_id, slot_num,
                timestamp, validity, invalidation_reason, is_cleaning_copy, source_record_id, checksum, content)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (seq_num) DO UPDATE SET
                validity = EXCLUDED.validity,
                invalidation_reason = EXCLUDED.invalidation_reason;
            """
            is_copy = rec.is_cleaning_copy
        else:
            sql = """
            INSERT OR REPLACE INTO log_records (record_id, seq_num, logical_op_id, file_id, file_path, version,
                record_type, payload_size, metadata_size, total_size, segment_id, slot_num,
                timestamp, validity, invalidation_reason, is_cleaning_copy, source_record_id, checksum, content)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            is_copy = 1 if rec.is_cleaning_copy else 0

        db.execute_update(sql, (
            rec.record_id,
            rec.seq_num,
            rec.logical_op_id,
            rec.file_id,
            rec.file_path,
            rec.version,
            rec.record_type.value if hasattr(rec.record_type, "value") else str(rec.record_type),
            rec.payload_size,
            rec.metadata_size,
            rec.total_size,
            rec.segment_id,
            rec.slot_num,
            rec.timestamp,
            rec.validity.value if hasattr(rec.validity, "value") else str(rec.validity),
            rec.invalidation_reason,
            is_copy,
            rec.source_record_id,
            rec.checksum,
            rec.content,
        ))

    @staticmethod
    def update_validity(record_id: str, validity: str, reason: str):
        """Updates validity status and reason of an existing record."""
        sql = "UPDATE log_records SET validity = %s, invalidation_reason = %s WHERE record_id = %s;"
        db.execute_update(sql, (validity, reason, record_id))

    @staticmethod
    def get_records(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM log_records ORDER BY seq_num DESC LIMIT %s OFFSET %s;"
        return db.execute_query(sql, (limit, offset))


class SegmentRepository:
    """Persistence operations for flash segment status and erase counts."""

    @staticmethod
    def sync_segment(segment: Segment):
        """Synchronizes current segment state with database."""
        state_str = segment.state.value if hasattr(segment.state, "value") else str(segment.state)
        now_str = "NOW()" if db.db_type == "POSTGRESQL" else ""
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO segments (segment_id, capacity_bytes, slot_count, occupied_slots, valid_bytes, obsolete_bytes, free_bytes, status, erase_count, first_append_seq, last_append_seq, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (segment_id) DO UPDATE SET
                occupied_slots = EXCLUDED.occupied_slots,
                valid_bytes = EXCLUDED.valid_bytes,
                obsolete_bytes = EXCLUDED.obsolete_bytes,
                free_bytes = EXCLUDED.free_bytes,
                status = EXCLUDED.status,
                erase_count = EXCLUDED.erase_count,
                first_append_seq = EXCLUDED.first_append_seq,
                last_append_seq = EXCLUDED.last_append_seq,
                updated_at = NOW();
            """
        else:
            sql = """
            INSERT OR REPLACE INTO segments (segment_id, capacity_bytes, slot_count, occupied_slots, valid_bytes, obsolete_bytes, free_bytes, status, erase_count, first_append_seq, last_append_seq, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, datetime('now'));
            """

        db.execute_update(sql, (
            segment.segment_id,
            segment.total_capacity_bytes,
            segment.slot_count,
            segment.occupied_slots,
            segment.valid_bytes,
            segment.obsolete_bytes,
            segment.free_bytes,
            state_str,
            segment.erase_count,
            segment.first_append_seq,
            segment.last_append_seq,
        ))

    @staticmethod
    def get_all_segments() -> List[Dict[str, Any]]:
        sql = "SELECT * FROM segments ORDER BY segment_id ASC;"
        return db.execute_query(sql)


class WorkloadRunRepository:
    """Historical workload benchmark run recorder."""

    @staticmethod
    def record_run(
        run_id: str,
        scenario: str,
        cleaning_policy: str,
        random_seed: int,
        operation_count: int,
        config: Dict[str, Any],
        start_time: str,
        end_time: str,
        status: str,
        metrics_summary: Dict[str, Any],
    ):
        cfg_str = json.dumps(config)
        metrics_str = json.dumps(metrics_summary)

        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO workload_runs (run_id, scenario, cleaning_policy, random_seed, operation_count, configuration, start_time, end_time, run_status, metrics_summary)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s::jsonb)
            ON CONFLICT (run_id) DO UPDATE SET
                end_time = EXCLUDED.end_time,
                run_status = EXCLUDED.run_status,
                metrics_summary = EXCLUDED.metrics_summary;
            """
        else:
            sql = """
            INSERT OR REPLACE INTO workload_runs (run_id, scenario, cleaning_policy, random_seed, operation_count, configuration, start_time, end_time, run_status, metrics_summary)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """

        db.execute_update(sql, (
            run_id,
            scenario,
            cleaning_policy,
            random_seed,
            operation_count,
            cfg_str,
            start_time,
            end_time,
            status,
            metrics_str,
        ))

    @staticmethod
    def list_runs(limit: int = 20) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM workload_runs ORDER BY start_time DESC LIMIT %s;"
        rows = db.execute_query(sql, (limit,))
        for r in rows:
            if isinstance(r.get("configuration"), str):
                try:
                    r["configuration"] = json.loads(r["configuration"])
                except Exception:
                    pass
            if isinstance(r.get("metrics_summary"), str):
                try:
                    r["metrics_summary"] = json.loads(r["metrics_summary"])
                except Exception:
                    pass
        return rows


class CleaningEventRepository:
    """Garbage collection audit trail recorder."""

    @staticmethod
    def record_event(
        event_id: str,
        victim_segment_id: int,
        policy: str,
        valid_copied: int,
        bytes_copied: int,
        reclaimed_bytes: int,
        dest_segments: List[int],
        reclaimed_id: int,
        outcome: str = "SUCCESS",
        timestamp: str = "",
        run_id: Optional[str] = None,
    ):
        dest_str = json.dumps(dest_segments)
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO cleaning_events (event_id, run_id, victim_segment_id, policy, valid_records_copied, bytes_copied, obsolete_bytes_reclaimed, destination_segments, reclaimed_segment_id, outcome, timestamp)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            dest_param = dest_segments
        else:
            sql = """
            INSERT OR REPLACE INTO cleaning_events (event_id, run_id, victim_segment_id, policy, valid_records_copied, bytes_copied, obsolete_bytes_reclaimed, destination_segments, reclaimed_segment_id, outcome, timestamp)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            dest_param = dest_str

        db.execute_update(sql, (
            event_id,
            run_id,
            victim_segment_id,
            policy,
            valid_copied,
            bytes_copied,
            reclaimed_bytes,
            dest_param,
            reclaimed_id,
            outcome,
            timestamp,
        ))

    @staticmethod
    def list_events(limit: int = 30) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM cleaning_events ORDER BY timestamp DESC LIMIT %s;"
        return db.execute_query(sql, (limit,))


class CheckpointRepository:
    """Crash-consistency checkpoint snapshots."""

    @staticmethod
    def save_checkpoint(
        checkpoint_id: str,
        seq_num: int,
        active_seg: int,
        active_slot: int,
        index_snapshot: Dict[str, Any],
        checksum: str,
        created_at: str,
    ):
        snap_str = json.dumps(index_snapshot)
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO checkpoints (checkpoint_id, seq_num, active_segment_id, active_slot_num, index_snapshot, checksum, created_at, status)
            VALUES (%s, %s, %s, %s, %s::jsonb, %s, %s, 'VALID');
            """
        else:
            sql = """
            INSERT OR REPLACE INTO checkpoints (checkpoint_id, seq_num, active_segment_id, active_slot_num, index_snapshot, checksum, created_at, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'VALID');
            """
        db.execute_update(sql, (checkpoint_id, seq_num, active_seg, active_slot, snap_str, checksum, created_at))

    @staticmethod
    def list_checkpoints(limit: int = 20) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM checkpoints ORDER BY seq_num DESC LIMIT %s;"
        rows = db.execute_query(sql, (limit,))
        for r in rows:
            if isinstance(r.get("index_snapshot"), str):
                try:
                    r["index_snapshot"] = json.loads(r["index_snapshot"])
                except Exception:
                    pass
        return rows


class RecoveryEventRepository:
    """Audit recorder for crash recovery runs."""

    @staticmethod
    def record_recovery(report_dict: Dict[str, Any]):
        if db.db_type == "POSTGRESQL":
            sql = """
            INSERT INTO recovery_events (recovery_id, crash_seq, checkpoint_id_used, checkpoint_seq, records_scanned, records_replayed, torn_records_discarded, active_files_recovered, integrity_verified, recovery_duration_ms, message, recovered_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            integrity_val = report_dict.get("integrity_verified", True)
        else:
            sql = """
            INSERT OR REPLACE INTO recovery_events (recovery_id, crash_seq, checkpoint_id_used, checkpoint_seq, records_scanned, records_replayed, torn_records_discarded, active_files_recovered, integrity_verified, recovery_duration_ms, message, recovered_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            integrity_val = 1 if report_dict.get("integrity_verified", True) else 0

        db.execute_update(sql, (
            report_dict["recovery_id"],
            report_dict["crash_seq"],
            report_dict.get("checkpoint_id_used"),
            report_dict.get("checkpoint_seq", 0),
            report_dict.get("records_scanned", 0),
            report_dict.get("records_replayed", 0),
            report_dict.get("torn_records_discarded", 0),
            report_dict.get("active_files_recovered", 0),
            integrity_val,
            report_dict.get("recovery_duration_ms", 0.0),
            report_dict.get("message", ""),
            report_dict.get("timestamp", ""),
        ))

    @staticmethod
    def list_recoveries(limit: int = 20) -> List[Dict[str, Any]]:
        sql = "SELECT * FROM recovery_events ORDER BY recovered_at DESC LIMIT %s;"
        return db.execute_query(sql, (limit,))
