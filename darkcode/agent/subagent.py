from __future__ import annotations

from darkcode.agent.prompts import SUBAGENT
from darkcode.llm.base import Message
from darkcode.llm.registry import build
from darkcode.tools import base as tbase

READONLY = {"read_file", "list_dir", "grep", "fetch_url", "web_search", "dns_lookup",
            "http_fingerprint", "header_audit", "tls_info", "whois", "port_scan",
            "banner_grab", "dir_bruteforce", "sqli_probe", "xss_probe", "jwt_decode",
            "hash_identify", "encode", "entropy", "robots", "http_methods", "cors_check"}

async def run_subagent(task: str, parent, readonly: bool = False) -> str:
    cfg = parent.cfg
    provider = build(cfg)
    msgs = [Message("user", SUBAGENT.format(root=parent.root, perm=parent.perm, task=task))]
    schemas = [s for n, s in tbase.REGISTRY.items() if not readonly or n in READONLY]
    token = tbase.CTX.set(parent)
    try:
        for _ in range(cfg.agent.subagent_steps):
            text: list[str] = []; calls = []
            async for ev in provider.stream("Kamu subagent. Ringkas, langsung.", msgs, schemas):
                if ev["type"] == "delta": text.append(ev["text"])
                elif ev["type"] == "final": calls = ev["tool_calls"]
            msgs.append(Message("assistant", "".join(text), tool_calls=calls))
            if not calls: return "".join(text)
            for c in calls:
                msgs.append(Message("tool", await tbase.execute(c.name, c.args),
                                    tool_call_id=c.id, name=c.name))
        return "subagent: batas langkah tercapai"
    finally:
        tbase.CTX.reset(token)
        await provider.close()
