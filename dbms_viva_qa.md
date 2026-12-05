# FlashFS: Database Management Systems (DBMS) Viva Q&A

Comprehensive technical questions and answers designed for academic viva voce examinations and technical interviews.

---

### Q1: What database is used in FlashFS and why was it chosen?
**Answer:** PostgreSQL is used as the primary database with **Psycopg 3** as the native Python driver. PostgreSQL was selected for its advanced enterprise features, ACID compliance, robust multi-table transactions, JSONB document querying capabilities, and support for versioned migrations. The application also provides an automatic SQLite fallback mode so it can run zero-config out-of-the-box.

---

### Q2: How does FlashFS guarantee ACID properties during multi-table storage operations?
**Answer:**
- **Atomicity:** File operations update `files`, `file_versions`, `log_records`, and `segments` inside an explicit transaction context (`BEGIN ... COMMIT`). If any step fails (e.g., duplicate filename or segment allocation failure), `ROLLBACK` is triggered, leaving the database completely clean.
- **Consistency:** Enforced through schema constraints: primary keys (`file_id`, `record_id`), unique constraints (`uq_file_version`), foreign key cascades, and CHECK constraints (`validity IN ('VALID', 'OBSOLETE')`).
- **Isolation:** Transaction isolation prevents dirty reads when concurrent workloads or auto-play steps interact with file versions.
- **Durability:** Committed transactions write to persistent storage on disk (WAL in PostgreSQL or SQLite journal).

---

### Q3: Why is JSONB used in `workload_runs` and `checkpoints`?
**Answer:**
Workload benchmark configurations and checkpoint index snapshots feature variable structures (custom mixes, differing file counts, dynamic index mappings). JSONB stores structured, semi-structured document payloads while enabling native PostgreSQL GIN indexing for fast querying of configuration keys without schema alterations.

---

### Q4: Explain the purpose of SQL Views in FlashFS.
**Answer:**
Two analytical views are implemented:
1. `v_segment_summary`: Precomputes live percentage utilization and occupied bytes per flash segment, eliminating repetitive client-side joins and aggregation math.
2. `v_file_latest_versions`: Joins logical `files` with the latest record in `log_records` to present an authoritative view of current active file descriptors.

---

### Q5: How does FlashFS prevent SQL injection attacks?
**Answer:**
By enforcing **strict parameterized SQL** (`%s` placeholders in Psycopg 3, translated to `?` in SQLite fallback). No SQL query in FlashFS is ever constructed by string concatenation or interpolation with user input.

---

### Q6: What is the purpose of database checkpoints in crash recovery?
**Answer:**
Checkpoints periodicially snapshot the authoritative latest-version index. In the event of a system crash or power loss, the recovery engine does not need to scan and replay the log from the dawn of time; it jumps directly to the latest valid checkpoint and only replays committed records logged *after* that checkpoint sequence.
