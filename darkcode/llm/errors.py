from __future__ import annotations

HINTS = {
    400: "Request ditolak provider. Cek parameter.",
    401: "API key ditolak. Cek key profil atau DARKCODE_API_KEY.",
    403: "Key valid tapi tidak berhak atas model ini. Ganti profil atau model.",
    404: "Endpoint atau model tidak ada. Cek base_url dan nama model.",
    413: "Payload kebesaran. Kecilkan konteks.",
    429: "Rate limit. Turunkan konkurensi atau ganti profil.",
}


def explain(status: int, body: str = "") -> str:
    if 500 <= status < 600:
        hint = "Sisi provider bermasalah. Tunggu, coba lagi, atau ganti profil."
    else:
        hint = HINTS.get(status, "Error HTTP tak terduga dari provider.")
    detail = " ".join(body.split())
    if len(detail) > 300:
        detail = detail[:300] + "..."
    return hint + (f"\n  detail: {detail}" if detail else "")
