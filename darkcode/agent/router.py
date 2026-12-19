"""Router lapangan: muat tool-router.yaml, validasi, dan jadikan hint prompt.

Yaml bukan daftar tool -- isinya aturan sinyal -> tool. Semua nama tool di
situ harus ada di REGISTRY, kalau nggak, aturannya nunjuk tool hantu.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from darkcode.tools.base import REGISTRY
from darkcode.tools.ext import have

try:  # pyyaml opsional, ada parser cadangan
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

CANDIDATES = ("darkcode/tool-router.yaml", "tool-router.yaml", ".darkcode/tool-router.yaml")


@dataclass(frozen=True)
class Rule:
    signal: str
    tools: tuple[str, ...]
    mode: str = ""
    reason: str = ""


def path_for(root: Path) -> Path | None:
    for candidate in CANDIDATES:
        p = root / candidate
        if p.is_file():
            return p
    return None


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw


def _names(raw: str) -> tuple[str, ...]:
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return tuple(part.strip().strip("\"'") for part in raw.split(",") if part.strip())


def _parse_minimal(text: str) -> list[Rule]:
    rules: list[Rule] = []
    current: dict | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            stripped = stripped[2:]
            current = {}
            rules.append(current)  # type: ignore[arg-type]
        if current is None or ":" not in stripped:
            continue
        key, _, value = stripped.partition(":")
        key = key.strip()
        if key == "signal":
            current["signal"] = _scalar(value)
        elif key == "tool":
            current["tools"] = _names(value)
        elif key in {"mode", "reason"}:
            current[key] = _scalar(value)
    return [
        Rule(r["signal"], tuple(r.get("tools", ())), r.get("mode", ""), r.get("reason", ""))
        for r in rules  # type: ignore[union-attr]
        if r.get("signal") and r.get("tools")
    ]


def load(path: Path) -> list[Rule]:
    text = path.read_text()
    if yaml is not None:
        data = yaml.safe_load(text) or {}
        return [
            Rule(str(item["signal"]), tuple(item.get("tool") or ()),
                 str(item.get("mode") or ""), str(item.get("reason") or ""))
            for item in data.get("rules") or []
            if item.get("signal") and item.get("tool")
        ]
    return _parse_minimal(text)


def problems(rules: list[Rule]) -> list[str]:
    out = []
    for index, rule in enumerate(rules, 1):
        for name in rule.tools:
            if name not in REGISTRY:
                out.append(f"aturan {index} ({rule.signal}): tool {name!r} belum terdaftar")
    return out


def warnings(rules: list[Rule]) -> list[str]:
    out = []
    for index, rule in enumerate(rules, 1):
        for name in rule.tools:
            if name in REGISTRY and not have(name):
                out.append(f"aturan {index}: {name} belum terpasang")
    return out


def plan(rules: list[Rule], signal: str) -> list[Rule]:
    text = signal.lower()
    scored = []
    for index, rule in enumerate(rules):
        tokens = [t for t in re.split(r"[^a-z0-9.*>_/-]+", rule.signal.lower()) if len(t) > 2]
        hits = sum(1 for token in tokens if token in text)
        if hits:
            scored.append((hits, index, rule))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [rule for _, _, rule in scored[:2]] or rules[-1:]


def hint(rules: list[Rule]) -> str:
    if not rules:
        return ""
    lines = ["## Router lapangan (prioritas atas ke bawah)"]
    for index, rule in enumerate(rules, 1):
        marked = ", ".join(f"{name}[x]" if not have(name) else name for name in rule.tools)
        line = f"{index}. {rule.signal} -> {marked}"
        if rule.mode:
            line += f" ({rule.mode})"
        if rule.reason:
            line += f" -- {rule.reason}"
        lines.append(line)
    lines.append("Cocokkan sinyal yang benar-benar teramati dulu; jangan lompat ke aturan bawah.")
    lines.append("[x] = binary belum terpasang, jalankan install dulu atau pakai tool setara.")
    return "\n".join(lines)
