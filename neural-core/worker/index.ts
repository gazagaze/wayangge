export interface Env {
  DB: D1Database;
  CF_HUB_TOKEN: string;
}

const SCHEMA = `
CREATE TABLE IF NOT EXISTS nodes (
  id         TEXT PRIMARY KEY,
  payload    TEXT NOT NULL,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_nodes_created ON nodes (created_at);
`;

const json = (d: unknown, s = 200) =>
  new Response(JSON.stringify(d), {
    status: s,
    headers: { "content-type": "application/json" },
  });

export default {
  async fetch(req: Request, env: Env): Promise<Response> {
    const url = new URL(req.url);
    if (req.method !== "POST" || url.pathname !== "/rpc") {
      return json({ error: "not found" }, 404);
    }
    if (req.headers.get("x-core-token") !== env.CF_HUB_TOKEN) {
      return json({ error: "unauthorized" }, 401);
    }

    let body: { op?: string; args?: unknown[] };
    try {
      body = await req.json();
    } catch {
      return json({ error: "bad json" }, 400);
    }

    const { op, args = [] } = body;

    try {
      switch (op) {
        case "ping": {
          const row = await env.DB.prepare("SELECT 1 AS ok").first<{ ok: number }>();
          return json(row?.ok === 1);
        }
        case "migrate": {
          await env.DB.batch([env.DB.prepare("CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at INTEGER NOT NULL DEFAULT (unixepoch()))"), env.DB.prepare("CREATE INDEX IF NOT EXISTS idx_nodes_created ON nodes (created_at)")]);
          return json(true);
        }
        case "stats": {
          const { results } = await env.DB.prepare(
            `SELECT name FROM sqlite_master WHERE type = 'table'
               AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_cf_%'`
          ).all<{ name: string }>();
          const out: Record<string, number> = {};
          for (const { name } of results) {
            const c = await env.DB
              .prepare(`SELECT COUNT(*) AS n FROM "${name}"`)
              .first<{ n: number }>();
            out[name] = c?.n ?? 0;
          }
          return json(out);
        }
        default:
          return json({ error: `unknown op: ${op}` }, 400);
      }
    } catch (e) {
      return json({ error: e instanceof Error ? e.message : String(e) }, 500);
    }
  },
};
