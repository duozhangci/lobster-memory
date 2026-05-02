#!/usr/bin/env python3
"""
Lobster Memory — Initialize Local Agent Database
Creates the private SQLite database for a single agent.
"""

import sqlite3
import os
import sys

DB_PATH = os.environ.get("LOBSTER_LOCAL_DB", os.path.join(os.path.dirname(__file__), "..", "agent_memory.db"))
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "sql", "local_schema.sql")


def init_db(db_path=None, schema_path=None):
    db_path = db_path or DB_PATH
    schema_path = schema_path or SCHEMA_PATH

    if not os.path.exists(schema_path):
        print(f"✗ Schema file not found: {schema_path}")
        sys.exit(1)

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = sqlite3.connect(db_path)
    conn.executescript(schema_sql)
    conn.close()

    print(f"✓ Local database initialized: {db_path}")
    print("  Tables: conversations, messages, tasks, knowledge, executions, files")


if __name__ == "__main__":
    init_db()
