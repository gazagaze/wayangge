from __future__ import annotations


def estimate(messages) -> int:
    total = 0
    for m in messages:
        total += len(m.content or "")
        for c in m.tool_calls:
            total += len(c.name) + len(str(c.arguments))
    return total
