#!/usr/bin/env python3
"""
Lobster Memory — NAS Sync Utilities
Upload/download files to NAS File Browser with proper auth.
"""

import os
import sys
import json
import requests
from pathlib import Path


class NASSync:
    """Synchronize files between local filesystem and NAS File Browser."""

    def __init__(self, fb_url, fb_user, fb_pass):
        self.fb_url = fb_url.rstrip("/")
        self.fb_user = fb_user
        self.fb_pass = fb_pass
        self.token = None
        self.session = requests.Session()

    def login(self):
        """Authenticate with File Browser API."""
        resp = self.session.post(
            f"{self.fb_url}/api/login",
            json={"username": self.fb_user, "password": self.fb_pass},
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
        return False

    def upload(self, local_path, remote_path, override=True):
        """
        Upload a file using raw binary upload.
        
        IMPORTANT: Use raw binary, NOT multipart.
        PowerShell Invoke-RestMethod multipart corrupts files
        (writes boundary into content). Raw binary upload is safe.
        """
        if not os.path.exists(local_path):
            print(f"✗ File not found: {local_path}")
            return False

        with open(local_path, "rb") as f:
            resp = self.session.post(
                f"{self.fb_url}/api/resources/{remote_path.lstrip('/')}",
                params={"override": "true"} if override else {},
                headers={"Content-Type": "application/octet-stream"},
                data=f.read(),
                timeout=60,
            )
        return resp.status_code in [200, 201, 204]

    def download(self, remote_path, local_path):
        """Download a file from NAS."""
        resp = self.session.get(
            f"{self.fb_url}/api/raw/{remote_path.lstrip('/')}",
            timeout=60,
        )
        if resp.status_code == 200:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "wb") as f:
                f.write(resp.content)
            return True
        return False

    def list_dir(self, remote_path="/"):
        """List files in a remote directory."""
        resp = self.session.get(
            f"{self.fb_url}/api/resources/{remote_path.lstrip('/')}",
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json()
            return data.get("items", [])
        return []

    def delete(self, remote_path):
        """Delete a remote file."""
        resp = self.session.delete(
            f"{self.fb_url}/api/resources/{remote_path.lstrip('/')}",
            timeout=10,
        )
        return resp.status_code in [200, 204]


def upload_daily_summary(summary_text, date_str, config):
    """
    Upload a daily summary to NAS.
    
    This is the core function called by cron jobs.
    Uses raw binary upload via requests (equivalent to PowerShell Invoke-RestMethod).
    """
    sync = NASSync(config["fb_url"], config["fb_user"], config["fb_pass"])
    
    if not sync.login():
        print("✗ NAS login failed")
        return False

    # Write summary to temp file
    tmp_path = os.path.join(os.environ.get("TEMP", "/tmp"), f"_tw_summary_{date_str}.txt")
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(summary_text)

    # Upload
    remote_path = f"{config.get('fb_remote_dir', '/lobster-memory')}/daily-summaries/{date_str}.txt"
    success = sync.upload(tmp_path, remote_path)

    # Cleanup
    os.unlink(tmp_path)

    return success


if __name__ == "__main__":
    # Example usage
    fb_url = os.environ.get("LOBSTER_FB_URL", "http://192.168.1.62:8091")
    fb_user = os.environ.get("LOBSTER_FB_USER", "admin")
    fb_pass = os.environ.get("LOBSTER_FB_PASS", "")

    sync = NASSync(fb_url, fb_user, fb_pass)
    if sync.login():
        print("✓ Connected to NAS")
        items = sync.list_dir("/")
        print(f"  Root items: {len(items)}")
    else:
        print("✗ Connection failed")
