CREATE TABLE IF NOT EXISTS nodes (
  id         TEXT PRIMARY KEY,
  payload    TEXT NOT NULL,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
