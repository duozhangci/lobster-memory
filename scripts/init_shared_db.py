#!/usr/bin/env python3
"""
Lobster Memory — Initialize Shared Multi-Agent Database
Creates the shared SQLite database for cross-agent coordination.
"""

import sqlite3
import os
import sys

DB_PATH = os.environ.get(
    "LOBSTER_SHARED_DB",
    os.path.join(os.path.dirname(__file__), "..", "lobster_shared_layer.db")
)
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "sql", "shared_schema.sql")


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

    # Seed default workspace
    from datetime import datetime
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("""
        INSERT OR IGNORE INTO workspaces(workspace, description, created_at)
        VALUES ('default', 'Default multi-agent workspace', ?)
    """, (now,))
    conn.commit()
    conn.close()

    print(f"✓ Shared database initialized: {db_path}")
    print("  Tables: workspaces, agents, shared_tasks, shared_memories,")
    print("          shared_summaries, shared_artifacts, shared_events")


if __name__ == "__main__":
    init_db()
