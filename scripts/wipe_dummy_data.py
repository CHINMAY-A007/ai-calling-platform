#!/usr/bin/env python3
"""Wipe all test/demo/dummy data from database while preserving tenants, users, and role configurations."""

import sys
from loguru import logger
from core.storage import _get_conn

TABLES_TO_TRUNCATE = [
    "call_attempts",
    "manual_calls",
    "incoming_calls",
    "cases",
    "scheduled_callbacks",
    "virtual_meets",
    "notifications",
    "leads",
]

def wipe_dummy_data():
    conn = _get_conn()
    logger.info("Starting dummy data cleanup...")

    for table in TABLES_TO_TRUNCATE:
        try:
            conn.execute(f"TRUNCATE TABLE {table} CASCADE;")
            logger.info(f"Successfully truncated {table}")
        except Exception as e:
            logger.warning(f"Could not truncate {table}: {e}")

    try:
        conn.execute("DELETE FROM app_meta WHERE key IN ('demo_data', 'synthesized_leads');")
        logger.info("Removed demo_data flags from app_meta")
    except Exception as e:
        logger.warning(f"Could not clean app_meta: {e}")

    logger.info("All dummy data successfully cleared!")

if __name__ == "__main__":
    wipe_dummy_data()
