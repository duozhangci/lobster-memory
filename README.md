# Lobster Memory — AI Agent Persistent Memory System

> 🦞 A local-first, NAS-backed persistent memory system for AI agents.  
> Built for [OpenClaw/QClaw](https://github.com/nicepkg/openclaw) agents, works with any AI assistant.

## Why?

AI agents wake up fresh every session. They forget everything.  
Lobster Memory gives your agent a **permanent brain** — daily notes, shared knowledge, task tracking, multi-agent coordination — all stored locally and synced to your NAS.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     AI Agent (LLM)                       │
│  ┌───────────┐  ┌───────────┐  ┌───────────────────┐   │
│  │ MEMORY.md │  │ Daily .md │  │ Session Context   │   │
│  │ (curated) │  │ (raw log) │  │ (LCM/compaction)  │   │
│  └─────┬─────┘  └─────┬─────┘  └────────┬──────────┘   │
│        │              │                  │               │
│        ▼              ▼                  ▼               │
│  ┌──────────────────────────────────────────────────┐   │
│  │           Local SQLite (Private Brain)            │   │
│  │  conversations · messages · tasks · knowledge     │   │
│  │  executions · files                               │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │ Sync (Invoke-RestMethod)       │
│                         ▼                                │
│  ┌──────────────────────────────────────────────────┐   │
│  │        Shared SQLite (Multi-Agent Layer)          │   │
│  │  agents · shared_tasks · shared_memories          │   │
│  │  shared_summaries · shared_artifacts · events     │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                │
└─────────────────────────┼────────────────────────────────┘
                          ▼
              ┌───────────────────────┐
              │   NAS (File Browser)  │
              │   Daily Summaries     │
              │   DB Backups          │
              │   File Artifacts      │
              └───────────────────────┘
```

## Core Components

### 1. Memory Files (Markdown-first)
- **MEMORY.md** — Curated long-term memory (the "wisdom")
- **memory/YYYY-MM-DD.md** — Daily raw logs (the "journal")
- **memory/sessions/latest_session.md** — Session continuity

### 2. Local SQLite Database (`agent_memory.db`)
Private brain per agent. Tables:
| Table | Purpose |
|-------|---------|
| `conversations` | Session/conversation records |
| `messages` | Individual messages within conversations |
| `tasks` | Task/todo tracking with priorities |
| `knowledge` | Persistent key facts & lessons learned |
| `executions` | Cron/automated task run logs |
| `files` | File references & artifacts |

### 3. Shared SQLite Database (`lobster_shared_layer.db`)
Multi-agent coordination layer. Tables:
| Table | Purpose |
|-------|---------|
| `workspaces` | Workspace registry |
| `agents` | Agent registration & heartbeats |
| `shared_tasks` | Cross-agent task queue with leasing |
| `shared_memories` | Verified shared knowledge |
| `shared_summaries` | Daily/period summaries |
| `shared_artifacts` | File/document references |
| `shared_events` | Event log |

### 4. NAS Sync Layer
- File Browser API for file storage (daily summaries, DB backups)
- PowerShell `Invoke-RestMethod` for reliable API calls
- Fallback to local files on upload failure

### 5. Cron Automation
- **23:59 Daily Summary** — Auto-generate and upload daily summary to NAS
- **00:00 Memory Load** — Read latest session context for continuity

## Quick Start

### Prerequisites
- Python 3.6+
- A NAS with [File Browser](https://github.com/filebrowser/filebrowser) (or any REST file API)
- An AI agent that can execute shell commands (OpenClaw, Claude Code, etc.)

### 1. Initialize databases

```bash
# Local agent memory
python scripts/init_local_db.py

# Shared multi-agent layer
python scripts/init_shared_db.py
```

### 2. Configure your agent

Copy `examples/agent-config.env` and fill in your details:

```bash
LOBSTER_AGENT_ID=my-agent
LOBSTER_WORKSPACE=default
LOBSTER_HOST_ID=my-machine

# NAS File Browser
LOBSTER_FB_URL=http://192.168.1.62:8091
LOBSTER_FB_USER=your-user
LOBSTER_FB_PASS=your-password

# Paths
LOBSTER_LOCAL_DB=./agent_memory.db
LOBSTER_SHARED_DB=./lobster_shared_layer.db
LOBSTER_MEMORY_DIR=./memory
```

### 3. Register your agent

```bash
python scripts/register_agent.py
```

### 4. Set up daily summary cron

See `docs/cron-setup.md` for OpenClaw cron configuration.

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Markdown-first memory** | Human-readable, git-friendly, no lock-in |
| **SQLite over Postgres** | Zero-config, file-based, easy backup/sync |
| **Local + Shared split** | Privacy: private thoughts stay local, only verified facts shared |
| **Escalation rules** | Local → Shared only when: verified + no secrets + useful to others + sourced |
| **Invoke-RestMethod over curl** | curl JSON escaping is broken in PowerShell (7-day 403 saga) |
| **Fallback to local files** | NAS down → write locally, sync when back up |

## Lessons Learned (the hard way)

1. **curl.exe in PowerShell** — JSON parameter escaping causes 403 on File Browser API. Use `Invoke-RestMethod`.
2. **PowerShell multipart** — `Invoke-RestMethod` multipart uploads corrupt files (boundary written to content). Use raw binary upload.
3. **NAS URL length** — File Browser paths > 259 chars return HTTP 414. Keep paths short.
4. **UTF-8 BOM** — Windows Excel needs BOM for CSV. Use `utf-8-sig` encoding.
5. **Cron payload** — Agent instructions in cron must be explicit about tool choice (e.g., "must use Invoke-RestMethod, do not use curl").

## File Structure

```
lobster-memory/
├── README.md
├── LICENSE
├── sql/
│   ├── local_schema.sql          # Agent private DB schema
│   └── shared_schema.sql         # Multi-agent shared layer schema
├── scripts/
│   ├── init_local_db.py          # Initialize local SQLite
│   ├── init_shared_db.py         # Initialize shared SQLite
│   ├── shared_layer_client.py    # Full client: auth, upload, register, heartbeat
│   ├── daily_summary.py          # Generate & upload daily summary
│   └── nas_sync.py               # NAS file sync utilities
├── docs/
│   ├── architecture.md           # Detailed architecture doc
│   ├── cron-setup.md             # Cron task configuration
│   ├── multi-agent-guide.md      # Multi-agent coordination guide
│   └── troubleshooting.md        # Common issues & fixes
└── examples/
    ├── agent-config.env          # Example configuration
    └── cron-payload.json         # Example cron task payload
```

## License

MIT
