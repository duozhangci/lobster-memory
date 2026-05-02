# Architecture

## Overview

Lobster Memory is a **three-tier** persistent memory system for AI agents:

1. **Markdown Files** — Human-readable, git-friendly, immediate context
2. **Local SQLite** — Private agent brain (structured queries, fast search)
3. **Shared SQLite** — Multi-agent coordination (tasks, knowledge, events)
4. **NAS Sync** — Off-device backup and cross-device access

## Data Flow

```
Agent Session
    │
    ├──► MEMORY.md (curated long-term memory)
    ├──► memory/YYYY-MM-DD.md (daily raw log)
    ├──► memory/sessions/latest_session.md (session continuity)
    │
    ├──► Local SQLite
    │    ├── conversations, messages (raw history)
    │    ├── tasks (todo tracking)
    │    ├── knowledge (persistent facts)
    │    ├── executions (cron logs)
    │    └── files (artifact references)
    │
    └──► Shared SQLite (escalation only)
         ├── agents (registration + heartbeats)
         ├── shared_tasks (cross-agent task queue)
         ├── shared_memories (verified knowledge)
         ├── shared_summaries (daily summaries)
         ├── shared_artifacts (shared files)
         └── shared_events (event log)
              │
              └──► NAS File Browser (backup + remote access)
```

## Escalation Rules

Content moves from local → shared only when ALL conditions are met:

| Condition | Meaning |
|-----------|---------|
| ✅ Verified | Fact-checked, not speculation |
| ✅ No secrets | No passwords, tokens, PII |
| ✅ Useful to others | Other agents would benefit |
| ✅ Sourced | Can trace back to origin |

**Never escalate:**
- Raw chain-of-thought
- Unverified hypotheses
- Debug noise
- Credentials or tokens

## Cron Jobs

### Daily Summary (23:59)
1. Read `memory/YYYY-MM-DD.md` (or `latest_session.md` as fallback)
2. Generate 200-400 word summary
3. Write to local `memory/YYYY-MM-DD-summary.md`
4. Upload to NAS via `Invoke-RestMethod` (NOT curl)
5. If upload fails, keep local copy

### Memory Load (00:00)
1. Read `memory/sessions/latest_session.md`
2. Inject into next session context

## Known Issues

| Issue | Status | Workaround |
|-------|--------|------------|
| NAS DB POST endpoints return empty | Bug | Use File Browser text files instead |
| curl.exe 403 in PowerShell | Fixed | Use `Invoke-RestMethod` |
| PowerShell multipart corrupts uploads | Known | Use raw binary upload |
| File Browser URL > 259 chars → 414 | Known | Keep paths short |
