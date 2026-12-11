CREATE TABLE IF NOT EXISTS nodes (
  id         TEXT PRIMARY KEY,
  payload    TEXT NOT NULL,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_nodes_created ON nodes (created_at);
