"""
Pytest configuration and fixtures for FlashFS test suite.
"""

import pytest
from app import create_app
from simulation.engine import LFSEngine
from simulation.cleaner import CleaningPolicy


@pytest.fixture
def fresh_engine():
    """Provides an isolated in-memory LFSEngine instance for unit tests."""
    return LFSEngine(
        segment_count=4,
        slots_per_segment=4,
        slot_capacity_bytes=512,
        metadata_overhead_bytes=64,
        default_cleaning_policy=CleaningPolicy.GREEDY,
    )


@pytest.fixture
def client():
    """Provides a Flask test client."""
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client
