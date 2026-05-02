-- Lobster Memory — Multi-Agent Shared Layer Schema
-- Purpose: Central shared knowledge/task registry for multiple independent agents
-- Storage: Shared file (lobster_shared_layer.db), synced via NAS
--
-- Design principles:
-- 1. Shared layer stores only collaboration-safe data
-- 2. Each agent keeps its own private/local database
-- 3. Sensitive chain-of-thought, scratchpads, and raw local memory stay local
-- 4. Escalation rule: local → shared only when verified + no secrets + useful + sourced

PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

-- Workspace registry
CREATE TABLE IF NOT EXISTS workspaces (
    workspace TEXT PRIMARY KEY,
    description TEXT,
    created_at TEXT NOT NULL,
    metadata TEXT
);

-- Agent registration and heartbeats
CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    host_id TEXT,
    agent_type TEXT,
    role TEXT,
    status TEXT NOT NULL DEFAULT 'offline',
    capabilities TEXT,
    last_heartbeat_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace)
);

-- Cross-agent task queue with leasing
CREATE TABLE IF NOT EXISTS shared_tasks (
    task_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    priority INTEGER NOT NULL DEFAULT 0,
    created_by TEXT NOT NULL,
    assigned_to TEXT,
    parent_task_id TEXT,
    lease_owner TEXT,
    lease_expires_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    metadata TEXT,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace),
    FOREIGN KEY (assigned_to) REFERENCES agents(agent_id),
    FOREIGN KEY (parent_task_id) REFERENCES shared_tasks(task_id)
);

-- Verified shared knowledge
CREATE TABLE IF NOT EXISTS shared_memories (
    memory_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    memory_type TEXT NOT NULL,
    topic TEXT,
    content TEXT NOT NULL,
    source_agent_id TEXT,
    source_task_id TEXT,
    confidence REAL DEFAULT 0.5,
    importance REAL DEFAULT 0.5,
    freshness_score REAL DEFAULT 1.0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    expires_at TEXT,
    metadata TEXT,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace),
    FOREIGN KEY (source_agent_id) REFERENCES agents(agent_id),
    FOREIGN KEY (source_task_id) REFERENCES shared_tasks(task_id)
);

-- Daily/period summaries
CREATE TABLE IF NOT EXISTS shared_summaries (
    summary_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    scope TEXT NOT NULL DEFAULT 'workspace',
    summary_date TEXT NOT NULL,
    produced_by TEXT,
    total_messages INTEGER DEFAULT 0,
    total_tasks INTEGER DEFAULT 0,
    completed_tasks INTEGER DEFAULT 0,
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace),
    FOREIGN KEY (produced_by) REFERENCES agents(agent_id)
);

-- File/document references
CREATE TABLE IF NOT EXISTS shared_artifacts (
    artifact_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    task_id TEXT,
    source_agent_id TEXT,
    artifact_type TEXT NOT NULL,
    uri TEXT NOT NULL,
    checksum TEXT,
    created_at TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace),
    FOREIGN KEY (task_id) REFERENCES shared_tasks(task_id),
    FOREIGN KEY (source_agent_id) REFERENCES agents(agent_id)
);

-- Event log
CREATE TABLE IF NOT EXISTS shared_events (
    event_id TEXT PRIMARY KEY,
    workspace TEXT NOT NULL,
    event_type TEXT NOT NULL,
    source_agent_id TEXT,
    entity_type TEXT,
    entity_id TEXT,
    payload TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (workspace) REFERENCES workspaces(workspace),
    FOREIGN KEY (source_agent_id) REFERENCES agents(agent_id)
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_agents_workspace ON agents(workspace);
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);
CREATE INDEX IF NOT EXISTS idx_tasks_workspace_status ON shared_tasks(workspace, status);
CREATE INDEX IF NOT EXISTS idx_tasks_assigned_to ON shared_tasks(assigned_to);
CREATE INDEX IF NOT EXISTS idx_tasks_lease_owner ON shared_tasks(lease_owner);
CREATE INDEX IF NOT EXISTS idx_memories_workspace_type ON shared_memories(workspace, memory_type);
CREATE INDEX IF NOT EXISTS idx_memories_topic ON shared_memories(topic);
CREATE INDEX IF NOT EXISTS idx_memories_updated_at ON shared_memories(updated_at);
CREATE INDEX IF NOT EXISTS idx_summaries_workspace_date ON shared_summaries(workspace, summary_date);
CREATE INDEX IF NOT EXISTS idx_artifacts_workspace_type ON shared_artifacts(workspace, artifact_type);
CREATE INDEX IF NOT EXISTS idx_events_workspace_created ON shared_events(workspace, created_at);

-- Seed a default workspace (edit values before use):
-- INSERT INTO workspaces(workspace, description, created_at, metadata)
-- VALUES ('default', 'Main multi-agent workspace', datetime('now'), '{}');
