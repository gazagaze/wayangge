from __future__ import annotations

import base64
import binascii
import codecs
import hashlib
import math
import re
from collections import Counter

from darkcode.tools.base import tool
from darkcode.tools.wordlists import PASSWORDS

HASH_SIGNS = (
    (32, "md5 / ntlm / md4"),
    (40, "sha1"),
    (56, "sha224"),
    (64, "sha256"),
    (96, "sha384"),
    (128, "sha512 / whirlpool"),
)


@tool("hash_identify", "Identifikasi tipe hash dari panjang & charset.",
      {"type": "object", "properties": {"value": {"type": "string"}},
       "required": ["value"]}, category="crypto")
async def hash_identify(value: str) -> str:
    v = value.strip()
    guesses = []
    if re.fullmatch(r"\$2[aby]\$.{56}", v):
        guesses.append("bcrypt")
    if re.fullmatch(r"\$argon2(id|i|d)\$.*", v):
        guesses.append("argon2")
    if re.fullmatch(r"\$6\$.*", v):
        guesses.append("sha512crypt")
    if re.fullmatch(r"\$1\$.*", v):
        guesses.append("md5crypt")
    if re.fullmatch(r"\$pbkdf2-sha256\$.*", v):
        guesses.append("pbkdf2-sha256")
    for length, name in HASH_SIGNS:
        if len(v) == length and re.fullmatch(r"[a-fA-F0-9]+", v):
            guesses.append(name)
    if re.fullmatch(r"[A-Za-z0-9+/]{22}==", v):
        guesses.append("base64 (16 byte)")
    return ", ".join(dict.fromkeys(guesses)) or "tidak dikenal"


@tool("hash_crack", "Crack hash umum dengan wordlist + variasi sederhana.",
      {"type": "object", "properties": {
          "hash": {"type": "string"}, "algo": {"type": "string"},
          "words": {"type": "array", "items": {"type": "string"}}},
       "required": ["hash"]}, danger="safe", category="crypto")
async def hash_crack(hash: str, algo: str = "md5",
                     words: list[str] | None = None) -> str:
    target = hash.strip().lower()
    try:
        fn = getattr(hashlib, algo)
    except AttributeError:
        return f"ERROR: algoritma {algo} tidak didukung"
    for word in words or list(PASSWORDS):
        for variant in (word, word.capitalize(), word.upper(), word + "1", word + "123"):
            if fn(variant.encode()).hexdigest() == target:
                return f"COCOK: {variant}"
    return "tidak ditemukan di wordlist"


@tool("encode", "Encode/decode: base64, base32, hex, url, rot13, binary.",
      {"type": "object", "properties": {
          "value": {"type": "string"},
          "scheme": {"type": "string"}, "decode": {"type": "boolean"}},
       "required": ["value", "scheme"]}, category="crypto")
async def encode(value: str, scheme: str = "base64", decode: bool = False) -> str:
    s = scheme.lower()
    try:
        if s == "base64":
            return (base64.b64decode(value).decode(errors="replace") if decode
                    else base64.b64encode(value.encode()).decode())
        if s == "base32":
            return (base64.b32decode(value).decode(errors="replace") if decode
                    else base64.b32encode(value.encode()).decode())
        if s == "hex":
            return (bytes.fromhex(value).decode(errors="replace") if decode
                    else value.encode().hex())
        if s == "url":
            from urllib.parse import quote, unquote
            return unquote(value) if decode else quote(value, safe="")
        if s == "rot13":
            return codecs.decode(value, "rot13")
        if s == "binary":
            return (bytes(int(b, 2) for b in value.split()).decode(errors="replace")
                    if decode else " ".join(f"{b:08b}" for b in value.encode()))
    except (binascii.Error, ValueError) as exc:
        return f"ERROR: {exc}"
    return f"ERROR: scheme {scheme} tidak dikenal"


@tool("xor_bruteforce", "Brute-force XOR 1 byte dan tampilkan kandidat terbaca.",
      {"type": "object", "properties": {"hexdata": {"type": "string"}},
       "required": ["hexdata"]}, category="crypto")
async def xor_bruteforce(hexdata: str) -> str:
    try:
        data = bytes.fromhex(hexdata)
    except ValueError:
        return "ERROR: masukkan hex valid"
    scored = []
    for key in range(256):
        out = bytes(b ^ key for b in data)
        printable = sum(32 <= b < 127 for b in out) / max(len(out), 1)
        scored.append((printable, key, out))
    scored.sort(reverse=True)
    return "\n".join(f"key=0x{k:02x} ({p:.0%} printable): {o[:80].decode(errors='replace')}"
                     for p, k, o in scored[:8])


@tool("entropy", "Hitung entropi Shannon (deteksi terenkripsi/terkompresi).",
      {"type": "object", "properties": {"value": {"type": "string"}},
       "required": ["value"]}, category="crypto")
async def entropy(value: str) -> str:
    data = value.encode()
    counts = Counter(data)
    total = len(data)
    ent = -sum((c / total) * math.log2(c / total) for c in counts.values())
    verdict = "rendah (teks/terstruktur)" if ent < 4 else (
        "sedang" if ent < 7 else "tinggi (terenkripsi/terkompresi)")
    return f"Entropi: {ent:.3f} bit/byte — {verdict}"