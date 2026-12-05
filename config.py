"""
FlashFS Configuration Module.
Loads environment variables and provides configuration objects for Flask,
PostgreSQL database connections, and default simulation parameters.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent

# Load .env file
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration settings."""

    # Flask Settings
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "flashfs-dev-secret-key-super-secure-2026")
    DEBUG = os.getenv("FLASK_DEBUG", "True").lower() in ("true", "1", "t")
    PORT = int(os.getenv("FLASK_PORT", "5000"))

    # PostgreSQL Database Settings
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "flashfs")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

    # SQLite Fallback Settings
    USE_SQLITE_FALLBACK = os.getenv("USE_SQLITE_FALLBACK", "True").lower() in ("true", "1", "t")
    SQLITE_DB_PATH = str(BASE_DIR / os.getenv("SQLITE_DB_PATH", "flashfs.db"))

    # LFS Simulation Default Parameters
    SIM_DEFAULT_SEGMENTS = int(os.getenv("SIM_DEFAULT_SEGMENTS", "8"))
    SIM_SLOTS_PER_SEGMENT = int(os.getenv("SIM_SLOTS_PER_SEGMENT", "8"))
    SIM_SLOT_CAPACITY_BYTES = int(os.getenv("SIM_SLOT_CAPACITY_BYTES", "512"))
    SIM_RECORD_METADATA_BYTES = int(os.getenv("SIM_RECORD_METADATA_BYTES", "64"))
    SIM_DEFAULT_CLEANING_POLICY = os.getenv("SIM_DEFAULT_CLEANING_POLICY", "GREEDY")

    @classmethod
    def get_pg_conn_info(cls) -> dict:
        """Returns connection dictionary for psycopg 3."""
        return {
            "host": cls.DB_HOST,
            "port": cls.DB_PORT,
            "dbname": cls.DB_NAME,
            "user": cls.DB_USER,
            "password": cls.DB_PASSWORD,
        }
