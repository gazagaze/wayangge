from __future__ import annotations


def truncate(value: object, limit: int = 4000) -> str:
    text = "" if value is None else str(value)
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 3)] + "..."


def one_line(value: object, limit: int = 120) -> str:
    return " ".join(truncate(value, limit).split())
