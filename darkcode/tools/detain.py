"""Tool penahan: tandai temuan untuk ditahan atau dirilis."""
from __future__ import annotations

from darkcode.ml import detain
from darkcode.tools.base import tool


@tool("detain_add", "Tahan temuan supaya tidak dieksekusi sendiri. Wajib ada alasan.",
      {"type": "object",
       "properties": {"kind": {"type": "string"}, "target": {"type": "string"},
                      "reason": {"type": "string"}, "evidence": {"type": "string"},
                      "risk": {"type": "string"}},
       "required": ["kind", "target", "reason"]},
      danger="safe", category="ml")
async def detain_add(kind: str, target: str, reason: str,
                     evidence: str = "", risk: str = "medium") -> str:
    rec = detain.hold(kind, target, reason, evidence, risk)
    return f"ditahan #{rec['id']}: {kind} @ {target} ({risk})"


@tool("detain_list", "Daftar temuan yang ditahan.",
      {"type": "object", "properties": {"state": {"type": "string"}}},
      danger="safe", category="ml")
async def detain_list(state: str = "ditahan") -> str:
    return detain.render(state)


@tool("detain_release", "Rilis temuan yang ditahan supaya boleh dieksekusi.",
      {"type": "object",
       "properties": {"id": {"type": "integer"}, "note": {"type": "string"}},
       "required": ["id"]}, danger="safe", category="ml")
async def detain_release(id: int, note: str = "") -> str:
    rec = detain.release(id, note)
    return f"dirilis #{rec['id']}" if rec else f"id {id} tidak ada"
