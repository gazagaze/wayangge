from __future__ import annotations

import asyncio

from darkcode.agent.loop import run_turn
from darkcode.llm import fake
from darkcode.llm.base import Message
from darkcode.tools.base import tool


@tool("boom_test", "tool yang selalu melempar", {"type": "object", "properties": {}},
      category="ext")
async def boom_test() -> str:
    raise RuntimeError("meledak")


class Cfg:
    max_turns = 1


class Budget:
    context_budget = 200
    auto_compact = True


class CfgLuas:
    max_turns = 10


async def _run(script, history=None, cfg=None):
    fake.SCRIPT = script
    seen = []

    async def emit(kind, text):
        seen.append((kind, text))

    text = await run_turn(fake.FakeProvider(), cfg or Cfg(),
                          history if history is not None else [], "sys", emit)
    return text, seen


def test_tool_error_tidak_mematikan_turn():
    text, seen = asyncio.run(_run([
        {"text": "coba", "calls": [{"id": "c1", "name": "boom_test", "args": {}}]},
    ]))
    assert text == "coba"
    assert any(kind == "tool" and "meledak" in body for kind, body in seen)


def test_max_turns_mengembalikan_teks_terakhir():
    text, _ = asyncio.run(_run([
        {"text": "akhir", "calls": [{"id": "c1", "name": "boom_test", "args": {}}]},
    ]))
    assert text == "akhir"


def test_history_dipangkas():
    cfg = type("C", (), {"max_turns": 1, "model": Budget()})()
    history = [Message("user", "task awal")]
    for i in range(40):
        history.append(Message("assistant", f"assistant {i} " + "x" * 80))
        history.append(Message("user", [{"type": "tool_result", "tool_use_id": str(i),
                                         "content": "y" * 80}]))
    text, seen = asyncio.run(_run([{"text": "ok"}], history=history, cfg=cfg))
    assert text == "ok"
    assert len(history) <= 7
    assert history[0].content == "task awal"
    assert any("dipangkas" in body for kind, body in seen)


def test_tool_sama_berulang_dihentikan():
    # 3x call yang sama -> deteksi stagnan -> sesi ditutup
    script = [
        {"text": "lagi", "calls": [{"id": f"c{i}", "name": "external_status", "args": {}}]}
        for i in range(3)
    ]
    text, seen = asyncio.run(_run(script, cfg=CfgLuas()))
    assert text == "lagi"
    # setelah refactor, deteksi loop memakai kata "stagnan" bukan "berulang"
    assert any("stagnan" in body for kind, body in seen)
