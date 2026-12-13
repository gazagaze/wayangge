from __future__ import annotations

from darkcode.agent.context import ToolContext
from darkcode.agent.prompts import SUBAGENT
from darkcode.llm.base import Message
from darkcode.llm.registry import build
from darkcode.tools import base as tbase

READONLY = {"read_file", "list_dir", "glob", "grep", "fetch_url", "web_search",
            "dns_lookup", "http_fingerprint", "header_audit", "tls_info", "whois",
            "port_scan", "banner_grab", "dir_bruteforce", "sqli_probe", "xss_probe",
            "jwt_decode", "hash_identify", "encode", "entropy", "robots",
            "http_methods", "cors_check"}


async def run_subagent(task: str, parent: ToolContext, readonly: bool = False) -> str:
    cfg = parent.cfg
    provider = build(cfg)
    msgs = [Message("user", SUBAGENT.format(root=parent.root, perm=parent.perm, task=task))]
    allowed = [s for n, s in tbase.REGISTRY.items() if not readonly or n in READONLY]
    schemas = [s.openai_schema() for s in allowed]
    token = tbase.CTX.set(parent)
    try:
        for _ in range(cfg.agent.subagent_steps):
            calls = []
            text = []
            async for ev in provider.stream(msgs, schemas, "Kamu subagent. Ringkas, langsung."):
                if ev["type"] == "text":
                    text.append(ev["text"])
                elif ev["type"] == "final":
                    calls = ev["tool_calls"]
            msgs.append(Message("assistant", "".join(text), tool_calls=calls))
            if not calls:
                return "".join(text)
            for call in calls:
                result = await tbase.execute(call.name, call.arguments)
                msgs.append(Message("tool", result, tool_call_id=call.id, name=call.name))
        return "subagent: batas langkah tercapai"
    finally:
        tbase.CTX.reset(token)
        await provider.close()