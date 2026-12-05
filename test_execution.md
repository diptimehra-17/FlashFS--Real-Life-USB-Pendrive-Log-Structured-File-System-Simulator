# FlashFS Test Execution Instructions

This document provides instructions for executing the automated test suite and verifying all components of the simulation engine, API routes, and database layer.

---

## 1. Running the Automated Test Suite

From the root project directory:

```powershell
# Run all tests with verbose output
.\.venv\Scripts\python.exe -m pytest -v
```

Expected Output:
```
tests/test_api.py::test_api_health PASSED
tests/test_api.py::test_file_crud_api PASSED
tests/test_api.py::test_segments_and_metrics_api PASSED
tests/test_api.py::test_checkpoint_and_recovery_api PASSED
tests/test_api.py::test_root_index_html PASSED
tests/test_api.py::test_workload_run_api PASSED
tests/test_api.py::test_diagnostics_api PASSED
tests/test_database.py::test_database_manager_status PASSED
tests/test_database.py::test_file_repository_crud PASSED
tests/test_database.py::test_log_record_repository_persistence PASSED
tests/test_metrics.py::test_write_amplification_calculation PASSED
tests/test_metrics.py::test_waf_zero_logical_bytes_safe PASSED
tests/test_metrics.py::test_cleaning_overhead_accounting PASSED
tests/test_records_and_engine.py::test_record_checksum_and_integrity PASSED
tests/test_records_and_engine.py::test_create_and_read_file PASSED
tests/test_records_and_engine.py::test_duplicate_file_creation_rejected PASSED
tests/test_records_and_engine.py::test_update_file_appends_and_invalidates PASSED
tests/test_records_and_engine.py::test_delete_appends_tombstone PASSED
tests/test_records_and_engine.py::test_restore_version_creates_new_append PASSED
tests/test_recovery.py::test_checkpoint_and_crash_recovery PASSED
tests/test_recovery.py::test_recovery_discards_torn_write PASSED
tests/test_segments_and_cleaner.py::test_sequential_slot_allocation_and_head_advance PASSED
tests/test_segments_and_cleaner.py::test_cleaner_reclaims_completely_obsolete_segment PASSED
tests/test_segments_and_cleaner.py::test_cleaner_relocates_live_records_and_updates_index PASSED
tests/test_segments_and_cleaner.py::test_cost_benefit_cleaning_policy PASSED
tests/test_workloads.py::test_deterministic_workload_reproducibility PASSED
tests/test_workloads.py::test_different_seeds_produce_different_sequences PASSED
tests/test_workloads.py::test_all_scenarios_generate_valid_ops PASSED

============================= 28 passed in 0.66s =============================
```

---

## 2. Running Individual Module Tests

To test only the simulation engine and out-of-place records:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_records_and_engine.py -v
```

To test segment garbage collection policies (Greedy, FIFO, Cost-Benefit):
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_segments_and_cleaner.py -v
```

To test crash recovery, checkpoints, and torn write discards:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_recovery.py -v
```

To test the deterministic workload generator:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_workloads.py -v
```

To test database transactions and Psycopg 3 repositories:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_database.py -v
```

To test Flask REST API endpoints:
```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api.py -v
```
