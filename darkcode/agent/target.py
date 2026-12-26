"""Normalisasi target: satu sumber kebenaran untuk host dan URL."""
from __future__ import annotations

import os
import re
from pathlib import Path


def bersih(t: str) -> str:
    t = (t or "").strip().strip("`'\"").strip()
    if not t:
        return ""
    kata = [k.strip(".,;:()[]<>") for k in re.split(r"\s+", t) if k.strip(".,;:()[]<>")]
    if not kata:
        return ""
    for k in kata:
        if "." in k and not k.endswith("."):
            return k
    return kata[0]


def normalize(t: str) -> str:
    t = bersih(t)
    if not t:
        return ""
    t = re.sub(r"^[a-z]+://", "", t)
    t = re.sub(r"[?#].*$", "", t)
    return t.rstrip("/")


def url(t: str) -> str:
    n = normalize(t)
    return "https://" + n if n else ""


def host(t: str) -> str:
    n = normalize(t)
    return n.split("/")[0] if n else ""


def current() -> str:
    t = (os.environ.get("WY_TARGET") or "").strip()
    if not t:
        try:
            t = (Path.home() / ".wayangge" / "last_target").read_text().strip()
        except OSError:
            t = ""
    return normalize(t)


def url_or(t: str = "") -> str:
    return url(t) or url(current())
