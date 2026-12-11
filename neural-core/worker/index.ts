import { Client } from "pg";

const OPS: Record<string, string> = {
  migrate: "",
  ping: "SELECT 1",
  episode_add: "INSERT INTO episodes(ts,task,result,score,model,node) VALUES(EXTRACT(EPOCH FROM NOW()),$1,$2,0,$3,$4) RETURNING id",
  episode_score: "UPDATE episodes SET score=$2 WHERE id=$1",
  episodes_low: "SELECT task,result,score FROM episodes WHERE score<6 ORDER BY score LIMIT $1",
  skill_upsert: "INSERT INTO skills(name,body,score,ts) VALUES($1,$2,$3,EXTRACT(EPOCH FROM NOW())) ON CONFLICT(name) DO UPDATE SET body=EXCLUDED.body, score=GREATEST(skills.score,EXCLUDED.score), ts=EXCLUDED.ts",
  skills_top: "SELECT name,body,score FROM skills ORDER BY score DESC LIMIT $1",
  fact_upsert: "INSERT INTO facts(key,value,confidence,source,ts) VALUES($1,$2,$3,$4,EXTRACT(EPOCH FROM NOW())) ON CONFLICT(key) DO UPDATE SET value=CASE WHEN EXCLUDED.confidence>=facts.confidence THEN EXCLUDED.value ELSE facts.value END, confidence=GREATEST(facts.confidence,EXCLUDED.confidence), ts=EXCLUDED.ts",
  facts_like: "SELECT key,value,confidence FROM facts WHERE key LIKE $1 OR value LIKE $1 ORDER BY confidence DESC LIMIT $2",
  facts_weak: "SELECT key,value,confidence FROM facts WHERE confidence<0.6 ORDER BY confidence LIMIT $1",
  lesson_add: "INSERT INTO lessons(ts,signature,lesson,score) VALUES(EXTRACT(EPOCH FROM NOW()),$1,$2,$3) ON CONFLICT(signature) DO UPDATE SET lesson=EXCLUDED.lesson, score=GREATEST(lessons.score,EXCLUDED.score)",
  lessons_for: "SELECT signature,lesson FROM lessons WHERE signature LIKE $1 OR lesson LIKE $1 ORDER BY score DESC LIMIT $2",
  failure_add: "INSERT INTO failures(ts,episode,tool,error,task) VALUES(EXTRACT(EPOCH FROM NOW()),$1,$2,$3,$4)",
  knowledge_add: "INSERT INTO knowledge(hash,url,title,chunk,ts) VALUES(md5($1||$3),$1,$2,$3,EXTRACT(EPOCH FROM NOW())) ON CONFLICT(hash) DO NOTHING RETURNING id",
  recall: "SELECT url,title,chunk FROM knowledge WHERE chunk LIKE $1 OR title LIKE $1 LIMIT $2",
  knowledge_unsummarized: "SELECT id,url,title,chunk FROM knowledge WHERE summarized=0 LIMIT $1",
  knowledge_mark: "UPDATE knowledge SET summarized=1 WHERE id = ANY($1::bigint[])",
  stats: "SELECT (SELECT COUNT(*) FROM episodes) a,(SELECT COUNT(*) FROM skills) b,(SELECT COUNT(*) FROM lessons) c,(SELECT COUNT(*) FROM failures) d,(SELECT COUNT(*) FROM facts) e,(SELECT COUNT(*) FROM knowledge) f",
};

export default {
  async fetch(req: Request, env: any): Promise<Response> {
    if (req.headers.get("x-core-token") !== env.CORE_TOKEN)
      return new Response("unauthorized", { status: 401 });

    const url = new URL(req.url);

    if (url.pathname === "/migrate") {
      const c = new Client(env.HYPERDRIVE.connectionString);
      await c.connect();
      const sql = await (await fetch(new URL("/schema.sql", req.url))).text().catch(() => "");
      for (const s of sql.split(";").map(x => x.trim()).filter(Boolean))
        await c.query(s);
      await c.end();
      return Response.json({ ok: true });
    }

    if (url.pathname !== "/rpc") return new Response("not found", { status: 404 });

    const { op, args } = await req.json<any>();
    const c = new Client(env.HYPERDRIVE.connectionString);
    await c.connect();
    try {
      if (op === "ping") return Response.json({ result: true });
      if (op === "knowledge_add") {
        const [u, t, ch] = args;
        const h = await c.query("SELECT id FROM knowledge WHERE hash=md5($1||$3)", [u, t, ch]);
        if (h.rowCount) return Response.json({ result: false });
        await c.query(OPS.knowledge_add, [u, t, ch]);
        return Response.json({ result: true });
      }
      if (op === "lessons_for") {
        const [txt, lim] = args;
        const words = String(txt).toLowerCase().match(/[a-z0-9_]{3,}/g)?.slice(0, 6) ?? [];
        if (!words.length) return Response.json({ result: [] });
        const clause = words.map((_, i) => `signature LIKE $${i + 1} OR lesson LIKE $${i + 1}`).join(" OR ");
        const r = await c.query(`SELECT signature,lesson FROM lessons WHERE ${clause} ORDER BY score DESC LIMIT ${Number(lim)}`,
          words.map(w => `%${w}%`));
        return Response.json({ result: r.rows });
      }
      if (op === "stats") {
        const r = await c.query(OPS.stats);
        const [a, b, cc, d, e, f] = Object.values(r.rows[0]) as any[];
        return Response.json({ result: { episodes: a, skills: b, lessons: cc, failures: d, facts: e, chunks: f } });
      }
      const sql = OPS[op];
      if (!sql) return Response.json({ error: "op tak dikenal" }, { status: 400 });
      const r = await c.query(sql, args ?? []);
      const result = r.rows.map(row => Object.values(row));
      return Response.json({ result: op.endsWith("_add") && r.rows[0] ? Object.values(r.rows[0])[0] : result });
    } finally {
      await c.end();
    }
  },
};
