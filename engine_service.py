"""
FlashFS Engine Service.
Initializes the global authoritative LFSEngine instance and synchronizes
actions with the persistent database repository.
"""

from simulation.engine import LFSEngine
from simulation.cleaner import CleaningPolicy
from database.repositories import (
    FileRepository,
    LogRecordRepository,
    SegmentRepository,
    CleaningEventRepository,
    CheckpointRepository,
    RecoveryEventRepository,
)
from config import Config

# Create the global simulation engine
engine = LFSEngine(
    segment_count=Config.SIM_DEFAULT_SEGMENTS,
    slots_per_segment=Config.SIM_SLOTS_PER_SEGMENT,
    slot_capacity_bytes=Config.SIM_SLOT_CAPACITY_BYTES,
    metadata_overhead_bytes=Config.SIM_RECORD_METADATA_BYTES,
    default_cleaning_policy=CleaningPolicy(Config.SIM_DEFAULT_CLEANING_POLICY),
)


def sync_engine_with_database():
    """Synchronizes segment states with the database."""
    for seg in engine.segment_manager.segments:
        SegmentRepository.sync_segment(seg)


# Initial sync
sync_engine_with_database()
