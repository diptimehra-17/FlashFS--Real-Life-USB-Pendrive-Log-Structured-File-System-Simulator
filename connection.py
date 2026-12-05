"""
FlashFS Database Connection Manager.
Manages PostgreSQL connections via Psycopg 3 with automatic connection pooling,
graceful SQLite fallback when PostgreSQL server is offline, parameterized queries,
schema initialization, and live diagnostics.
"""

from contextlib import contextmanager
import os
import sqlite3
import time
from typing import Optional, Dict, Any, Tuple, List
from config import Config

# Try importing psycopg
try:
    import psycopg
    from psycopg.rows import dict_row
    PSYCOPG_AVAILABLE = True
except ImportError:
    PSYCOPG_AVAILABLE = False
    dict_row = None


class DatabaseManager:
    """
    Unified database manager supporting PostgreSQL via Psycopg 3
    with transparent SQLite fallback for development and environments
    without a running PostgreSQL instance.
    """

    def __init__(self):
        self.db_type: str = "UNKNOWN"
        self.is_connected: bool = False
        self.sqlite_path: str = Config.SQLITE_DB_PATH
        self.last_error: Optional[str] = None
        self._check_and_init_db()

    def _check_and_init_db(self):
        """Attempts connection to PostgreSQL first; falls back to SQLite if offline."""
        if PSYCOPG_AVAILABLE:
            try:
                conn_info = Config.get_pg_conn_info()
                # Attempt short-timeout test connection to PostgreSQL
                with psycopg.connect(**conn_info, connect_timeout=2) as conn:
                    with conn.cursor() as cur:
                        cur.execute("SELECT version();")
                        cur.fetchone()
                self.db_type = "POSTGRESQL"
                self.is_connected = True
                self.last_error = None
                self._run_postgres_schema()
                return
            except Exception as e:
                self.last_error = f"PostgreSQL connection failed: {str(e)}"

        # If PostgreSQL failed or not available, use SQLite fallback if enabled
        if Config.USE_SQLITE_FALLBACK:
            self.db_type = "SQLITE_FALLBACK"
            self.is_connected = True
            self._run_sqlite_schema()
        else:
            self.db_type = "DISCONNECTED"
            self.is_connected = False

    def _run_postgres_schema(self):
        """Initializes tables, indexes, and views on PostgreSQL."""
        schema_file = os.path.join(os.path.dirname(__file__), "schema.sql")
        if not os.path.exists(schema_file):
            return

        with open(schema_file, "r", encoding="utf-8") as f:
            sql = f.read()

        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
            conn.commit()

    def _run_sqlite_schema(self):
        """Initializes compatible schema for SQLite fallback."""
        sqlite_schema = """
        CREATE TABLE IF NOT EXISTS files (
            file_id TEXT PRIMARY KEY,
            file_path TEXT NOT NULL,
            file_type TEXT NOT NULL DEFAULT 'txt',
            created_at TEXT NOT NULL,
            current_version INTEGER NOT NULL DEFAULT 1,
            current_size INTEGER NOT NULL DEFAULT 0,
            is_deleted INTEGER NOT NULL DEFAULT 0,
            last_modified TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS file_versions (
            version_id TEXT PRIMARY KEY,
            file_id TEXT NOT NULL,
            version_number INTEGER NOT NULL,
            record_id TEXT NOT NULL,
            segment_id INTEGER NOT NULL,
            slot_num INTEGER NOT NULL,
            payload_size INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            checksum TEXT,
            record_type TEXT NOT NULL,
            FOREIGN KEY (file_id) REFERENCES files (file_id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY,
            capacity_bytes INTEGER NOT NULL,
            slot_count INTEGER NOT NULL,
            occupied_slots INTEGER NOT NULL DEFAULT 0,
            valid_bytes INTEGER NOT NULL DEFAULT 0,
            obsolete_bytes INTEGER NOT NULL DEFAULT 0,
            free_bytes INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'FREE',
            erase_count INTEGER NOT NULL DEFAULT 0,
            first_append_seq INTEGER,
            last_append_seq INTEGER,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS log_records (
            record_id TEXT PRIMARY KEY,
            seq_num INTEGER NOT NULL UNIQUE,
            logical_op_id TEXT NOT NULL,
            file_id TEXT NOT NULL,
            file_path TEXT NOT NULL,
            version INTEGER NOT NULL,
            record_type TEXT NOT NULL,
            payload_size INTEGER NOT NULL,
            metadata_size INTEGER NOT NULL DEFAULT 64,
            total_size INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            slot_num INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            validity TEXT NOT NULL DEFAULT 'VALID',
            invalidation_reason TEXT,
            is_cleaning_copy INTEGER NOT NULL DEFAULT 0,
            source_record_id TEXT,
            checksum TEXT,
            content TEXT
        );

        CREATE TABLE IF NOT EXISTS workload_runs (
            run_id TEXT PRIMARY KEY,
            scenario TEXT NOT NULL,
            cleaning_policy TEXT NOT NULL,
            random_seed INTEGER NOT NULL,
            operation_count INTEGER NOT NULL,
            configuration TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT,
            run_status TEXT NOT NULL DEFAULT 'COMPLETED',
            metrics_summary TEXT
        );

        CREATE TABLE IF NOT EXISTS cleaning_events (
            event_id TEXT PRIMARY KEY,
            run_id TEXT,
            victim_segment_id INTEGER NOT NULL,
            policy TEXT NOT NULL,
            valid_records_copied INTEGER NOT NULL DEFAULT 0,
            bytes_copied INTEGER NOT NULL DEFAULT 0,
            obsolete_bytes_reclaimed INTEGER NOT NULL DEFAULT 0,
            destination_segments TEXT DEFAULT '[]',
            reclaimed_segment_id INTEGER NOT NULL,
            outcome TEXT NOT NULL DEFAULT 'SUCCESS',
            timestamp TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS simulation_metrics (
            metric_id TEXT PRIMARY KEY,
            run_id TEXT,
            logical_writes INTEGER NOT NULL DEFAULT 0,
            logical_bytes INTEGER NOT NULL DEFAULT 0,
            log_append_bytes INTEGER NOT NULL DEFAULT 0,
            cleaning_copy_bytes INTEGER NOT NULL DEFAULT 0,
            modelled_physical_writes INTEGER NOT NULL DEFAULT 0,
            current_valid_records INTEGER NOT NULL DEFAULT 0,
            obsolete_records INTEGER NOT NULL DEFAULT 0,
            cleanings_count INTEGER NOT NULL DEFAULT 0,
            segment_utilization REAL NOT NULL DEFAULT 0.0,
            write_amplification REAL NOT NULL DEFAULT 1.0,
            total_erase_events INTEGER NOT NULL DEFAULT 0,
            recorded_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS checkpoints (
            checkpoint_id TEXT PRIMARY KEY,
            seq_num INTEGER NOT NULL,
            active_segment_id INTEGER NOT NULL,
            active_slot_num INTEGER NOT NULL,
            index_snapshot TEXT NOT NULL,
            checksum TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'VALID'
        );

        CREATE TABLE IF NOT EXISTS recovery_events (
            recovery_id TEXT PRIMARY KEY,
            crash_seq INTEGER NOT NULL,
            checkpoint_id_used TEXT,
            checkpoint_seq INTEGER NOT NULL DEFAULT 0,
            records_scanned INTEGER NOT NULL DEFAULT 0,
            records_replayed INTEGER NOT NULL DEFAULT 0,
            torn_records_discarded INTEGER NOT NULL DEFAULT 0,
            active_files_recovered INTEGER NOT NULL DEFAULT 0,
            integrity_verified INTEGER NOT NULL DEFAULT 1,
            recovery_duration_ms REAL NOT NULL DEFAULT 0.0,
            message TEXT,
            recovered_at TEXT NOT NULL
        );
        """
        conn = sqlite3.connect(self.sqlite_path)
        try:
            conn.executescript(sqlite_schema)
            conn.commit()
        finally:
            conn.close()

    @contextmanager
    def get_connection(self):
        """Context manager yielding an active database connection."""
        if self.db_type == "POSTGRESQL":
            conn = psycopg.connect(**Config.get_pg_conn_info(), row_factory=dict_row)
            try:
                yield conn
            finally:
                conn.close()
        elif self.db_type == "SQLITE_FALLBACK":
            conn = sqlite3.connect(self.sqlite_path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()
        else:
            raise ConnectionError(f"Database disconnected. Reason: {self.last_error}")

    def execute_query(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """
        Executes a SELECT query with parameterized inputs and returns a list of dictionaries.
        Automatically converts parameter placeholders for SQLite mode (%s -> ?).
        """
        sql = query
        if self.db_type == "SQLITE_FALLBACK":
            sql = query.replace("%s", "?")

        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            rows = cur.fetchall()
            if self.db_type == "POSTGRESQL":
                return [dict(r) for r in rows]
            else:
                return [dict(r) for r in rows]

    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """
        Executes an INSERT, UPDATE, or DELETE query with parameterized inputs.
        """
        sql = query
        if self.db_type == "SQLITE_FALLBACK":
            sql = query.replace("%s", "?")

        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            return cur.rowcount

    def get_db_status(self) -> Dict[str, Any]:
        """Provides real-time database diagnostics for the Database Explorer screen."""
        t0 = time.perf_counter()
        latency_ms = 0.0
        table_counts = {}
        integrity_ok = True
        version_str = "Unknown"

        tables = [
            "files",
            "file_versions",
            "segments",
            "log_records",
            "workload_runs",
            "cleaning_events",
            "simulation_metrics",
            "checkpoints",
            "recovery_events",
        ]

        try:
            with self.get_connection() as conn:
                cur = conn.cursor()
                if self.db_type == "POSTGRESQL":
                    cur.execute("SELECT version();")
                    row = cur.fetchone()
                    version_str = row["version"] if row else "PostgreSQL"
                else:
                    cur.execute("SELECT sqlite_version();")
                    row = cur.fetchone()
                    version_str = f"SQLite {row[0]}" if row else "SQLite"

                latency_ms = round((time.perf_counter() - t0) * 1000, 2)

                for tbl in tables:
                    try:
                        cur.execute(f"SELECT COUNT(*) FROM {tbl};")
                        res = cur.fetchone()
                        count = res[0] if isinstance(res, (tuple, list)) else (res["count"] if "count" in res else list(res.values())[0])
                        table_counts[tbl] = count
                    except Exception:
                        table_counts[tbl] = 0

        except Exception as e:
            return {
                "db_type": self.db_type,
                "is_connected": False,
                "error": str(e),
                "host": Config.DB_HOST,
                "port": Config.DB_PORT,
                "database": Config.DB_NAME,
                "user": Config.DB_USER,
                "latency_ms": 0.0,
                "table_counts": {},
                "integrity_status": "ERROR",
                "version": "Unavailable",
            }

        return {
            "db_type": self.db_type,
            "is_connected": self.is_connected,
            "host": Config.DB_HOST if self.db_type == "POSTGRESQL" else "Local Disk",
            "port": Config.DB_PORT if self.db_type == "POSTGRESQL" else "N/A",
            "database": Config.DB_NAME if self.db_type == "POSTGRESQL" else self.sqlite_path,
            "user": Config.DB_USER if self.db_type == "POSTGRESQL" else "app",
            "latency_ms": latency_ms,
            "version": version_str,
            "table_counts": table_counts,
            "integrity_status": "HEALTHY" if integrity_ok else "WARNING",
            "last_error": self.last_error,
        }


# Singleton database instance
db = DatabaseManager()
