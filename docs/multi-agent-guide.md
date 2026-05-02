# Multi-Agent Coordination Guide

## How Multiple Agents Work Together

Lobster Memory uses a **shared layer** pattern: each agent has its own private brain (local SQLite) and contributes verified knowledge to a shared database.

## Agent Lifecycle

### 1. Startup — Register

```python
from shared_layer_client import SharedLayerDB

db = SharedLayerDB("lobster_shared_layer.db")
db.connect()
db.register_agent(
    agent_id="my-agent",
    workspace="default",
    host_id="server-1",
    agent_type="assistant",
    role="researcher",
    capabilities=["web_search", "data_analysis"],
)
```

### 2. Running — Heartbeat

Send periodic heartbeats (every 30-60 seconds):

```python
db.heartbeat("my-agent")
```

### 3. Claim a Task

Atomically claim a task from the shared queue:

```python
claimed = db.claim_task("task-123", "my-agent", lease_minutes=10)
if claimed:
    # Do the work...
    pass
```

### 4. Share Knowledge

Only share verified, non-sensitive knowledge:

```python
db.add_shared_memory(
    memory_id="fact-001",
    workspace="default",
    memory_type="fact",
    topic="API Endpoint",
    content="File Browser API uses X-Auth header with JWT token",
    source_agent_id="my-agent",
    confidence=0.95,
    importance=0.7,
)
```

### 5. Shutdown — Mark Offline

```python
conn.execute(
    "UPDATE agents SET status='offline', updated_at=datetime('now') WHERE agent_id=?",
    ("my-agent",)
)
```

## Escalation Rules

**Before writing to shared layer, ask:**

1. ✅ Is this verified? (Not speculation or guess)
2. ✅ Is this safe? (No passwords, tokens, PII)
3. ✅ Is this useful? (Would another agent benefit?)
4. ✅ Is this sourced? (Can we trace where it came from?)

If ANY answer is "no" → keep it local.

## Task Leasing

To prevent multiple agents from working on the same task:

```sql
UPDATE shared_tasks
SET lease_owner='agent-a',
    lease_expires_at=datetime('now', '+10 minutes'),
    assigned_to='agent-a'
WHERE task_id='task-123'
  AND (lease_owner IS NULL OR lease_expires_at < datetime('now'));
```

If `rowcount > 0`, the claim succeeded. Otherwise, another agent has it.

## Real-World Example

```
Agent A (personal_assistant)
  → Registers in shared layer
  → Finds pending task: "Research competitor pricing"
  → Claims task
  → Does research locally
  → Shares verified findings to shared_memories
  → Marks task complete
  → Logs event to shared_events

Agent B (coordinator)
  → Sees task completed event
  → Reads shared memory for findings
  → Creates follow-up task
```
