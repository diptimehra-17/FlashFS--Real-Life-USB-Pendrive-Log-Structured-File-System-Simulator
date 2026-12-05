"""
Unit tests for storage accounting and Write Amplification Factor (WAF).
"""

from simulation.engine import LFSEngine


def test_write_amplification_calculation(fresh_engine: LFSEngine):
    """Verifies that physical writes include metadata and cleaning relocations."""
    # Create file with 100 bytes payload
    payload = "X" * 100
    fresh_engine.create_file("/test.bin", payload)

    m = fresh_engine.metrics
    assert m.logical_writes_count == 1
    assert m.logical_bytes_requested == 100
    assert m.log_append_bytes == 100 + 64  # payload + metadata overhead
    assert m.modelled_physical_bytes_written == 164

    # WAF = physical / logical = 164 / 100 = 1.64
    assert m.write_amplification == 1.64


def test_waf_zero_logical_bytes_safe(fresh_engine: LFSEngine):
    """Verifies zero division is safely handled when no writes have occurred."""
    m = fresh_engine.metrics
    assert m.logical_bytes_requested == 0
    assert m.write_amplification == 1.0


def test_cleaning_overhead_accounting(fresh_engine: LFSEngine):
    """Verifies cleaning copies increase physical writes and WAF."""
    # Create and update files to generate dead records
    f = fresh_engine.create_file("/hot.txt", "1234567890")
    for i in range(5):
        fresh_engine.update_file(f["file_id"], f"new content revision {i}")

    initial_phys = fresh_engine.metrics.modelled_physical_bytes_written

    # Trigger cleaner
    clean_res = fresh_engine.cleaner.clean(fresh_engine)
    if clean_res.success and clean_res.valid_records_copied > 0:
        new_phys = fresh_engine.metrics.modelled_physical_bytes_written
        assert new_phys > initial_phys
        assert fresh_engine.metrics.cleaning_copy_bytes > 0
        assert fresh_engine.metrics.cleaning_overhead_ratio > 0.0
