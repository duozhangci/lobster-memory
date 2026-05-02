# Cron Setup

## OpenClaw Cron Configuration

Lobster Memory uses OpenClaw's built-in cron system for automated daily summaries.

### Daily Summary Cron Job

File: `~/.qclaw/cron/jobs.json`

```json
{
  "version": 1,
  "jobs": [
    {
      "id": "daily-summary-2359",
      "agentId": "main",
      "name": "23:59-Daily Summary",
      "enabled": true,
      "schedule": {
        "kind": "cron",
        "expr": "59 23 * * *",
        "tz": "America/Toronto"
      },
      "sessionTarget": "isolated",
      "wakeMode": "now",
      "payload": {
        "kind": "agentTurn",
        "message": "Execute daily summary: (1) Get today's date via session_status. (2) Read memory/{date}.md (fallback: latest_session.md). (3) Generate 200-400 word summary, write to memory/_tmp_summary.txt. (4) Upload to NAS: MUST use PowerShell Invoke-RestMethod, do NOT use curl. Login: $token=(Invoke-RestMethod -Uri http://NAS:8091/api/login -Method Post -Body '{\"username\":\"user\",\"password\":\"pass\"}' -ContentType application/json). Upload: Invoke-RestMethod -Uri 'http://NAS:8091/api/resources/path/to/daily-summaries/{date}.txt?override=true' -Method Post -Headers @{X-Auth=$token} -ContentType application/octet-stream -InFile memory/_tmp_summary.txt. If upload fails, save to memory/{date}-summary.md. Requirements: no HEARTBEAT_OK, no message tool, output ≤3 sentences.",
        "timeoutSeconds": 300
      },
      "delivery": {
        "mode": "announce",
        "channel": "feishu"
      }
    }
  ]
}
```

### Key Notes

1. **MUST use Invoke-RestMethod** — curl.exe in PowerShell has JSON parameter escaping bugs causing 403 errors
2. **Raw binary upload** — Use `Content-Type: application/octet-stream` + `-InFile`, NOT multipart
3. **Fallback** — If NAS upload fails, save locally as `memory/{date}-summary.md`
4. **sessionTarget: isolated** — Runs in a fresh session to avoid polluting main context
5. **Timezone** — Set `tz` to your actual timezone for correct scheduling

### Adding More Cron Jobs

You can add additional cron jobs for:
- Periodic knowledge compaction
- Heartbeat checks for multi-agent health
- Backup rotation
- Email/weather digests
