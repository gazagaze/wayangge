from __future__ import annotations
import httpx
from .config import Model

class ProviderError(Exception):
    pass

def _norm_openai(data: dict) -> dict:
    ch = data["choices"][0]["message"]
    return {"text": ch.get("content") or "", "usage": data.get("usage", {})}

def _norm_anthropic(data: dict) -> dict:
    parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
    u = data.get("usage", {})
    return {"text": "".join(parts),
            "usage": {"prompt_tokens": u.get("input_tokens", 0),
                      "completion_tokens": u.get("output_tokens", 0)}}

def _norm_gemini(data: dict) -> dict:
    cands = data.get("candidates") or []
    text = "".join(p.get("text", "") for p in cands[0]["content"].get("parts", [])) if cands else ""
    u = data.get("usageMetadata", {})
    return {"text": text,
            "usage": {"prompt_tokens": u.get("promptTokenCount", 0),
                      "completion_tokens": u.get("candidatesTokenCount", 0)}}

async def chat(model: Model, messages: list[dict], *, temperature=0.4,
               max_tokens=4096, timeout=180) -> dict:
    """Satu-satunya pintu keluar ke model. Semua bentuk API dinormalkan."""
    async with httpx.AsyncClient(timeout=timeout) as c:
        if model.kind == "openai_compat":
            r = await c.post(
                f"{model.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {model.api_key}"},
                json={"model": model.id, "messages": messages,
                      "temperature": temperature, "max_tokens": max_tokens},
            )
            r.raise_for_status()
            return _norm_openai(r.json())

        if model.kind == "anthropic":
            sys = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
            msgs = [m for m in messages if m["role"] != "system"]
            r = await c.post(
                f"{model.base_url}/v1/messages",
                headers={"x-api-key": model.api_key,
                         "anthropic-version": "2023-06-01"},
                json={"model": model.id, "system": sys, "messages": msgs,
                      "max_tokens": max_tokens, "temperature": temperature},
            )
            r.raise_for_status()
            return _norm_anthropic(r.json())

        if model.kind == "gemini":
            sys = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
            contents = [{"role": "user" if m["role"] == "user" else "model",
                         "parts": [{"text": m["content"]}]}
                        for m in messages if m["role"] != "system"]
            r = await c.post(
                f"{model.base_url}/v1beta/models/{model.id}:generateContent",
                params={"key": model.api_key},
                json={"contents": contents,
                      "systemInstruction": {"parts": [{"text": sys}]},
                      "generationConfig": {"temperature": temperature,
                                           "maxOutputTokens": max_tokens}},
            )
            r.raise_for_status()
            return _norm_gemini(r.json())

        raise ProviderError(f"kind tak dikenal: {model.kind}")