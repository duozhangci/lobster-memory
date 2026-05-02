#!/usr/bin/env python3
"""
Lobster Memory — Register Agent
Registers an agent in the shared layer database.
"""

import os
import sys
import json
import sqlite3
from datetime import datetime


def register_agent(
    db_path,
    agent_id,
    workspace="default",
    host_id="localhost",
    agent_type="assistant",
    role="personal_assistant",
    capabilities=None,
    metadata=None,
):
    """Register or update an agent in the shared layer."""
    conn = sqlite3.connect(db_path)
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    conn.execute("""
        INSERT OR REPLACE INTO agents(
            agent_id, workspace, host_id, agent_type, role, status,
            capabilities, last_heartbeat_at, created_at, updated_at, metadata
        ) VALUES(?, ?, ?, ?, ?, 'online', ?, ?, ?, ?, ?)
    """, [
        agent_id, workspace, host_id, agent_type, role,
        json.dumps(capabilities or []),
        now, now, now,
        json.dumps(metadata or {}),
    ])
    conn.commit()

    # Verify
    cursor = conn.execute(
        "SELECT agent_id, status, last_heartbeat_at FROM agents WHERE agent_id=?",
        (agent_id,),
    )
    row = cursor.fetchone()
    conn.close()

    if row:
        print(f"✓ Agent registered: {row[0]} [{row[1]}] last: {row[2]}")
        return True
    print("✗ Registration failed")
    return False


if __name__ == "__main__":
    db_path = os.environ.get(
        "LOBSTER_SHARED_DB",
        os.path.join(os.path.dirname(__file__), "..", "lobster_shared_layer.db")
    )

    if len(sys.argv) < 2:
        print("Usage: python register_agent.py <agent_id> [workspace] [host_id] [role]")
        print("Example: python register_agent.py my-agent default my-server coordinator")
        sys.exit(1)

    agent_id = sys.argv[1]
    workspace = sys.argv[2] if len(sys.argv) > 2 else "default"
    host_id = sys.argv[3] if len(sys.argv) > 3 else "localhost"
    role = sys.argv[4] if len(sys.argv) > 4 else "personal_assistant"

    register_agent(db_path, agent_id, workspace, host_id, role=role)
