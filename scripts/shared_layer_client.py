#!/usr/bin/env python3
"""
Lobster Memory — Shared Layer Client
Full client for: File Browser auth, DB upload/download, agent registration, heartbeats.
"""

import os
import sys
import json
import sqlite3
import requests
from datetime import datetime
from pathlib import Path


# ─── Configuration ────────────────────────────────────────────────────────────

def load_config():
    """Load config from environment variables with sensible defaults."""
    return {
        "agent_id": os.environ.get("LOBSTER_AGENT_ID", "main"),
        "workspace": os.environ.get("LOBSTER_WORKSPACE", "default"),
        "host_id": os.environ.get("LOBSTER_HOST_ID", "localhost"),
        "agent_type": os.environ.get("LOBSTER_AGENT_TYPE", "assistant"),
        "role": os.environ.get("LOBSTER_ROLE", "personal_assistant"),

        "fb_url": os.environ.get("LOBSTER_FB_URL", "http://192.168.1.62:8091"),
        "fb_user": os.environ.get("LOBSTER_FB_USER", "admin"),
        "fb_pass": os.environ.get("LOBSTER_FB_PASS", ""),

        "shared_db_path": os.environ.get(
            "LOBSTER_SHARED_DB",
            str(Path(__file__).parent.parent / "lobster_shared_layer.db")
        ),
        "local_db_path": os.environ.get(
            "LOBSTER_LOCAL_DB",
            str(Path(__file__).parent.parent / "agent_memory.db")
        ),
        "fb_remote_dir": os.environ.get("LOBSTER_FB_REMOTE_DIR", "/lobster-memory"),
    }


# ─── File Browser Client ─────────────────────────────────────────────────────

class FileBrowserClient:
    """Client for NAS File Browser REST API."""

    def __init__(self, base_url, username, password):
        self.base_url = base_url.rstrip("/")
")
        self.username = username
        self.password = password
        self.token = None
        self.session = requests.Session()

    def login(self):
        """Authenticate and get JWT token."""
        url = f"{self.base_url}/api/login"
        try:
            resp = self.session.post(
                url,
                json={"username": self.username, "password": self.password},
                timeout=10,
            )
            if resp.status_code == 200:
                try:
                    data = resp.json()
                    self.token = data.get("token") if isinstance(data, dict) else data
                except Exception:
                    self.token = resp.text.strip()
                self.session.headers.update({"X-Auth": self.token})
                return True
            print(f"✗ Login failed: {resp.status_code}")
            return False
        except Exception as e:
            print(f"✗ Login error: {e}")
            return False

    def upload_file(self, local_path, remote_path):
        """Upload file to NAS using raw binary (avoids multipart corruption)."""
        url = f"{self.base_url}/api/resources/{remote_path.lstrip('/')}"
        if not os.path.exists(local_path):
            print(f"✗ File not found: {local_path}")
            return False
        try:
            with open(local_path, "rb") as f:
                resp = self.session.post(
                    url,
                    params={"override": "true"},
                    headers={"Content-Type": "application/octet-stream"},
                    data=f.read(),
                    timeout=60,
                )
            return resp.status_code in [200, 201, 204]
        except Exception as e:
            print(f"✗ Upload error: {e}")
            return False

    def download_file(self, remote_path, local_path):
        """Download file from NAS."""
        url = f"{self.base_url}/api/raw/{remote_path.lstrip('/')}"
        try:
            resp = self.session.get(url, timeout=60)
            if resp.status_code == 200:
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                with open(local_path, "wb") as f:
                    f.write(resp.content)
                return True
            return False
        except Exception as e:
            print(f"✗ Download error: {e}")
            return False


# ─── Shared Layer Database ───────────────────────────────────────────────────

class SharedLayerDB:
    """Client for the shared multi-agent SQLite database."""

    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = None

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.execute("PRAGMA journal_mode=WAL")
            return True
        except Exception as e:
            print(f"✗ DB connection failed: {e}")
            return False

    def close(self):
        if self.conn:
            self.conn.close()

    def register_agent(self, agent_id, workspace, host_id, agent_type, role, capabilities=None, metadata=None):
        """Register or update an agent."""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        sql = """
        INSERT OR REPLACE INTO agents(
            agent_id, workspace, host_id, agent_type, role, status,
            capabilities, last_heartbeat_at, created_at, updated_at, metadata
        ) VALUES(?, ?, ?, ?, ?, 'online', ?, ?, ?, ?, ?)
        """
        try:
            self.conn.execute(sql, [
                agent_id, workspace, host_id, agent_type, role,
                json.dumps(capabilities or []),
                now, now, now,
                json.dumps(metadata or {}),
            ])
            self.conn.commit()
            return True
        except Exception as e:
            print(f"✗ Agent registration failed: {e}")
            return False

    def heartbeat(self, agent_id):
        """Send a heartbeat to mark agent as online."""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.conn.execute(
                "UPDATE agents SET status='online', last_heartbeat_at=?, updated_at=? WHERE agent_id=?",
                (now, now, agent_id),
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"✗ Heartbeat failed: {e}")
            return False

    def get_agents(self, workspace="default"):
        """List all agents in a workspace."""
        try:
            cursor = self.conn.execute(
                "SELECT agent_id, role, status, last_heartbeat_at FROM agents WHERE workspace=?",
                (workspace,),
            )
            return cursor.fetchall()
        except Exception as e:
            print(f"✗ Query failed: {e}")
            return []

    def claim_task(self, task_id, agent_id, lease_minutes=10):
        """Atomically claim a task (only if unclaimed or lease expired)."""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        expires = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")  # Simplified; use timedelta in production
        try:
            cursor = self.conn.execute("""
                UPDATE shared_tasks
                SET lease_owner=?, lease_expires_at=?, assigned_to=?, updated_at=?
                WHERE task_id=? AND (lease_owner IS NULL OR lease_expires_at < ?)
            """, (agent_id, expires, agent_id, now, task_id, now))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"✗ Task claim failed: {e}")
            return False

    def add_shared_memory(self, memory_id, workspace, memory_type, topic, content,
                          source_agent_id, confidence=0.8, importance=0.5):
        """Add verified knowledge to shared layer."""
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        try:
            self.conn.execute("""
                INSERT OR REPLACE INTO shared_memories(
                    memory_id, workspace, memory_type, topic, content,
                    source_agent_id, confidence, importance, freshness_score,
                    created_at, updated_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, 1.0, ?, ?)
            """, (memory_id, workspace, memory_type, topic, content,
                  source_agent_id, confidence, importance, now, now))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"✗ Add memory failed: {e}")
            return False


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    config = load_config()

    print("=" * 50)
    print("Lobster Memory — Shared Layer Client")
    print("=" * 50)

    # Connect to shared DB
    db = SharedLayerDB(config["shared_db_path"])
    if not db.connect():
        sys.exit(1)

    # Register agent
    db.register_agent(
        agent_id=config["agent_id"],
        workspace=config["workspace"],
        host_id=config["host_id"],
        agent_type=config["agent_type"],
        role=config["role"],
    )

    # Show registered agents
    print("\nRegistered agents:")
    for agent in db.get_agents(config["workspace"]):
        print(f"  - {agent[0]} ({agent[1]}) [{agent[2]}] last: {agent[3]}")

    # Sync to NAS
    fb = FileBrowserClient(config["fb_url"], config["fb_user"], config["fb_pass"])
    if fb.login():
        fb.upload_file(
            config["shared_db_path"],
            f"{config['fb_remote_dir']}/lobster_shared_layer.db",
        )

    db.close()
    print("\n✓ Done")


if __name__ == "__main__":
    main()
