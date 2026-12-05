# FlashFS Database Entity-Relationship (ER) Diagram

## 1. Relational Schema Architecture

The FlashFS database schema is designed to represent real-world storage engine metadata in a 3rd Normal Form (3NF) relational layout, featuring primary keys, foreign key constraints with cascade deletes, NOT NULL, CHECK constraints, and optimized indexes.

```mermaid
erDiagram
    files ||--o{ file_versions : "has history"
    files ||--o{ log_records : "referenced in log"
    segments ||--o{ log_records : "physically contains"
    workload_runs ||--o{ simulation_metrics : "records snapshots"
    workload_runs ||--o{ cleaning_events : "triggers GC"
    checkpoints ||--o{ recovery_events : "replayed from"

    files {
        varchar file_id PK
        varchar file_path
        varchar file_type
        timestamptz created_at
        int current_version
        int current_size
        boolean is_deleted
        timestamptz last_modified
    }

    file_versions {
        varchar version_id PK
        varchar file_id FK
        int version_number
        varchar record_id
        int segment_id
        int slot_num
        int payload_size
        timestamptz created_at
        varchar checksum
        varchar record_type
    }

    segments {
        int segment_id PK
        int capacity_bytes
        int slot_count
        int occupied_slots
        int valid_bytes
        int obsolete_bytes
        int free_bytes
        varchar status
        int erase_count
        int first_append_seq
        int last_append_seq
        timestamptz updated_at
    }

    log_records {
        varchar record_id PK
        int seq_num UK
        varchar logical_op_id
        varchar file_id
        varchar file_path
        int version
        varchar record_type
        int payload_size
        int metadata_size
        int total_size
        int segment_id FK
        int slot_num
        timestamptz timestamp
        varchar validity
        text invalidation_reason
        boolean is_cleaning_copy
        varchar source_record_id
        varchar checksum
        text content
    }

    workload_runs {
        varchar run_id PK
        varchar scenario
        varchar cleaning_policy
        int random_seed
        int operation_count
        jsonb configuration
        timestamptz start_time
        timestamptz end_time
        varchar run_status
        jsonb metrics_summary
    }

    cleaning_events {
        varchar event_id PK
        varchar run_id FK
        int victim_segment_id
        varchar policy
        int valid_records_copied
        int bytes_copied
        int obsolete_bytes_reclaimed
        int_array destination_segments
        int reclaimed_segment_id
        varchar outcome
        timestamptz timestamp
    }

    simulation_metrics {
        varchar metric_id PK
        varchar run_id FK
        int logical_writes
        int logical_bytes
        int log_append_bytes
        int cleaning_copy_bytes
        int modelled_physical_writes
        int current_valid_records
        int obsolete_records
        int cleanings_count
        numeric segment_utilization
        numeric write_amplification
        int total_erase_events
        timestamptz recorded_at
    }

    checkpoints {
        varchar checkpoint_id PK
        int seq_num
        int active_segment_id
        int active_slot_num
        jsonb index_snapshot
        varchar checksum
        timestamptz created_at
        varchar status
    }

    recovery_events {
        varchar recovery_id PK
        int crash_seq
        varchar checkpoint_id_used FK
        int checkpoint_seq
        int records_scanned
        int records_replayed
        int torn_records_discarded
        int active_files_recovered
        boolean integrity_verified
        numeric recovery_duration_ms
        text message
        timestamptz recovered_at
    }
```

---

## 2. Advanced Database Features Implemented

1. **Multi-Table Transactions:** All log-append operations atomically insert a `log_record`, update the corresponding `file` version and `file_versions` record, and refresh the target `segment` state within an explicit transaction.
2. **CHECK Constraints:** Enforces enumerated domains for `record_type IN ('CREATE', 'UPDATE', 'DELETE', 'CLEAN_COPY', 'CHECKPOINT')`, `validity IN ('VALID', 'OBSOLETE')`, and segment `status IN ('FREE', 'ACTIVE', 'SEALED', 'CLEANING')`.
3. **Compound & Filtered Indexes:**
   - `idx_log_records_segment` on `(segment_id, slot_num)` accelerates segment visualization queries.
   - `idx_files_is_deleted` optimizes active file lookups.
   - `idx_file_versions_file_id` accelerates historical drawer loading.
4. **JSONB Storage & GIN Indexes:** Used in `workload_runs.configuration` and `checkpoints.index_snapshot` for flexible schemaless metadata inspection.
5. **SQL Views:**
   - `v_segment_summary`: Computes live percentage utilization per flash segment.
   - `v_file_latest_versions`: Joins logical files with their physical segment and slot locations.
