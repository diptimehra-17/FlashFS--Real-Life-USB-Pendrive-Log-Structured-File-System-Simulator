-- FlashFS PostgreSQL Schema Definition
-- Advanced Log-Structured File System Simulator
-- Normalized Relational Schema with Constraints, Indexes, and Views

-- 1. files: Tracks logical file identities and their current active states
CREATE TABLE IF NOT EXISTS files (
    file_id VARCHAR(64) PRIMARY KEY,
    file_path VARCHAR(512) NOT NULL,
    file_type VARCHAR(32) NOT NULL DEFAULT 'txt',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    current_version INT NOT NULL DEFAULT 1,
    current_size INT NOT NULL DEFAULT 0,
    is_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    last_modified TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_files_path ON files (file_path);
CREATE INDEX IF NOT EXISTS idx_files_is_deleted ON files (is_deleted);

-- 2. file_versions: Tracks historical versions for each logical file
CREATE TABLE IF NOT EXISTS file_versions (
    version_id VARCHAR(64) PRIMARY KEY,
    file_id VARCHAR(64) NOT NULL REFERENCES files (file_id) ON DELETE CASCADE,
    version_number INT NOT NULL,
    record_id VARCHAR(64) NOT NULL,
    segment_id INT NOT NULL,
    slot_num INT NOT NULL,
    payload_size INT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    checksum VARCHAR(64),
    record_type VARCHAR(32) NOT NULL,
    CONSTRAINT uq_file_version UNIQUE (file_id, version_number)
);

CREATE INDEX IF NOT EXISTS idx_file_versions_file_id ON file_versions (file_id);

-- 3. segments: Physical flash storage segment status and wear metrics
CREATE TABLE IF NOT EXISTS segments (
    segment_id INT PRIMARY KEY,
    capacity_bytes INT NOT NULL,
    slot_count INT NOT NULL,
    occupied_slots INT NOT NULL DEFAULT 0,
    valid_bytes INT NOT NULL DEFAULT 0,
    obsolete_bytes INT NOT NULL DEFAULT 0,
    free_bytes INT NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL DEFAULT 'FREE' CHECK (status IN ('FREE', 'ACTIVE', 'SEALED', 'CLEANING')),
    erase_count INT NOT NULL DEFAULT 0,
    first_append_seq INT,
    last_append_seq INT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. log_records: Immutable append-only record log
CREATE TABLE IF NOT EXISTS log_records (
    record_id VARCHAR(64) PRIMARY KEY,
    seq_num INT NOT NULL UNIQUE,
    logical_op_id VARCHAR(64) NOT NULL,
    file_id VARCHAR(64) NOT NULL,
    file_path VARCHAR(512) NOT NULL,
    version INT NOT NULL,
    record_type VARCHAR(32) NOT NULL CHECK (record_type IN ('CREATE', 'UPDATE', 'DELETE', 'CLEAN_COPY', 'CHECKPOINT')),
    payload_size INT NOT NULL,
    metadata_size INT NOT NULL DEFAULT 64,
    total_size INT NOT NULL,
    segment_id INT NOT NULL,
    slot_num INT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    validity VARCHAR(32) NOT NULL DEFAULT 'VALID' CHECK (validity IN ('VALID', 'OBSOLETE')),
    invalidation_reason TEXT,
    is_cleaning_copy BOOLEAN NOT NULL DEFAULT FALSE,
    source_record_id VARCHAR(64),
    checksum VARCHAR(64),
    content TEXT
);

CREATE INDEX IF NOT EXISTS idx_log_records_file_id ON log_records (file_id);
CREATE INDEX IF NOT EXISTS idx_log_records_segment ON log_records (segment_id, slot_num);
CREATE INDEX IF NOT EXISTS idx_log_records_validity ON log_records (validity);
CREATE INDEX IF NOT EXISTS idx_log_records_type ON log_records (record_type);

-- 5. workload_runs: Historical benchmark experiment executions
CREATE TABLE IF NOT EXISTS workload_runs (
    run_id VARCHAR(64) PRIMARY KEY,
    scenario VARCHAR(64) NOT NULL,
    cleaning_policy VARCHAR(32) NOT NULL,
    random_seed INT NOT NULL,
    operation_count INT NOT NULL,
    configuration JSONB NOT NULL,
    start_time TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMPTZ,
    run_status VARCHAR(32) NOT NULL DEFAULT 'COMPLETED' CHECK (run_status IN ('RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    metrics_summary JSONB
);

-- 6. cleaning_events: Garbage collection audit trail
CREATE TABLE IF NOT EXISTS cleaning_events (
    event_id VARCHAR(64) PRIMARY KEY,
    run_id VARCHAR(64) REFERENCES workload_runs (run_id) ON DELETE SET NULL,
    victim_segment_id INT NOT NULL,
    policy VARCHAR(32) NOT NULL,
    valid_records_copied INT NOT NULL DEFAULT 0,
    bytes_copied INT NOT NULL DEFAULT 0,
    obsolete_bytes_reclaimed INT NOT NULL DEFAULT 0,
    destination_segments INT[] DEFAULT '{}',
    reclaimed_segment_id INT NOT NULL,
    outcome VARCHAR(32) NOT NULL DEFAULT 'SUCCESS',
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cleaning_events_victim ON cleaning_events (victim_segment_id);

-- 7. simulation_metrics: Time-series snapshots of storage metrics
CREATE TABLE IF NOT EXISTS simulation_metrics (
    metric_id VARCHAR(64) PRIMARY KEY,
    run_id VARCHAR(64) REFERENCES workload_runs (run_id) ON DELETE CASCADE,
    logical_writes INT NOT NULL DEFAULT 0,
    logical_bytes INT NOT NULL DEFAULT 0,
    log_append_bytes INT NOT NULL DEFAULT 0,
    cleaning_copy_bytes INT NOT NULL DEFAULT 0,
    modelled_physical_writes INT NOT NULL DEFAULT 0,
    current_valid_records INT NOT NULL DEFAULT 0,
    obsolete_records INT NOT NULL DEFAULT 0,
    cleanings_count INT NOT NULL DEFAULT 0,
    segment_utilization NUMERIC(6, 4) NOT NULL DEFAULT 0.0,
    write_amplification NUMERIC(6, 4) NOT NULL DEFAULT 1.0,
    total_erase_events INT NOT NULL DEFAULT 0,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 8. checkpoints: Crash-consistency snapshots of LFS metadata
CREATE TABLE IF NOT EXISTS checkpoints (
    checkpoint_id VARCHAR(64) PRIMARY KEY,
    seq_num INT NOT NULL,
    active_segment_id INT NOT NULL,
    active_slot_num INT NOT NULL,
    index_snapshot JSONB NOT NULL,
    checksum VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(32) NOT NULL DEFAULT 'VALID'
);

CREATE INDEX IF NOT EXISTS idx_checkpoints_seq ON checkpoints (seq_num);

-- 9. recovery_events: Audit reports of simulated crash recoveries
CREATE TABLE IF NOT EXISTS recovery_events (
    recovery_id VARCHAR(64) PRIMARY KEY,
    crash_seq INT NOT NULL,
    checkpoint_id_used VARCHAR(64) REFERENCES checkpoints (checkpoint_id) ON DELETE SET NULL,
    checkpoint_seq INT NOT NULL DEFAULT 0,
    records_scanned INT NOT NULL DEFAULT 0,
    records_replayed INT NOT NULL DEFAULT 0,
    torn_records_discarded INT NOT NULL DEFAULT 0,
    active_files_recovered INT NOT NULL DEFAULT 0,
    integrity_verified BOOLEAN NOT NULL DEFAULT TRUE,
    recovery_duration_ms NUMERIC(10, 2) NOT NULL DEFAULT 0.0,
    message TEXT,
    recovered_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Analytical SQL Views
CREATE OR REPLACE VIEW v_segment_summary AS
SELECT
    segment_id,
    capacity_bytes,
    slot_count,
    occupied_slots,
    valid_bytes,
    obsolete_bytes,
    free_bytes,
    status,
    erase_count,
    ROUND((valid_bytes::numeric / NULLIF(capacity_bytes, 0)::numeric) * 100, 2) AS utilization_percent
FROM segments;

CREATE OR REPLACE VIEW v_file_latest_versions AS
SELECT
    f.file_id,
    f.file_path,
    f.file_type,
    f.current_version,
    f.current_size,
    f.is_deleted,
    lr.segment_id,
    lr.slot_num,
    lr.record_id,
    lr.checksum
FROM files f
LEFT JOIN log_records lr ON lr.file_id = f.file_id AND lr.version = f.current_version AND lr.validity = 'VALID';
