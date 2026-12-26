"""Panduan per teknologi: checklist serang + seed endpoint khas stack."""
from __future__ import annotations

import os
from pathlib import Path

DIRS = tuple(p for p in (
    Path(os.environ["WY_PLAYBOOKS"]) if os.environ.get("WY_PLAYBOOKS") else None,
    Path(__file__).resolve().parents[2] / "playbooks",
    Path.home() / ".wayangge" / "kb" / "playbooks") if p)

ALIAS = {
    "aem": ("aem", "adobe experience", "cq5", "granite", "crx"),
    "spring": ("spring", "actuator", "whitelabel", "jolokia"),
    "laravel": ("laravel", "ignition", "x-powered-by: php/8"),
    "symfony": ("symfony", "_profiler", "x-debug-token"),
    "nextjs": ("next.js", "_next", "__next_data__"),
    "wordpress": ("wordpress", "wp-content", "wp-json"),
    "graphql": ("graphql", "graphiql", "apollo"),
    "jwt": ("jwt", "bearer", "authorization"),
    "s3": ("s3", "amazonaws", "accessdenied"),
    "azure-easyauth": ("easyauth", ".auth/me", "azurewebsites"),
    "php": ("php", "x-powered-by: php", "phpsessid"),
}

SEED = {
    "aem": ("/crx/packmgr/service.jsp", "/system/console/bundles", "/bin/querybuilder.json?path=/content",
            "/content.infinity.json", "/libs/granite/core/content/login.html", "/.json"),
    "spring": ("/actuator", "/actuator/env", "/actuator/heapdump", "/actuator/mappings",
               "/jolokia/list", "/v2/api-docs", "/v3/api-docs"),
    "laravel": ("/.env", "/storage/logs/laravel.log", "/_ignition/execute-solution",
                "/telescope", "/horizon", "/api/user"),
    "symfony": ("/_profiler", "/_profiler/phpinfo", "/app_dev.php", "/_fragment?_path="),
    "nextjs": ("/_next/static/", "/api/", "/__next_data__"),
    "wordpress": ("/wp-json/wp/v2/users", "/xmlrpc.php", "/wp-login.php", "/wp-config.php.bak",
                  "/?rest_route=/wp/v2/users", "/wp-content/debug.log"),
    "graphql": ("/graphql", "/graphiql", "/v1/graphql", "/api/graphql"),
    "jwt": ("/.well-known/jwks.json", "/api/me", "/api/token"),
    "s3": ("/?list-type=2", "/?acl", "/?policy"),
    "azure-easyauth": ("/.auth/me", "/.auth/login/aad", "/.auth/logout"),
    "php": ("/phpinfo.php", "/index.php.bak", "/.php.bak", "/info.php"),
}


def _kunci(tech: str) -> list[str]:
    low = (tech or "").lower()
    return [k for k, v in ALIAS.items() if any(a in low for a in v)]


def hint(tech: str) -> str:
    kunci = _kunci(tech)
    if not kunci:
        return ""
    potong: list[str] = []
    for d in DIRS:
        if not d.is_dir():
            continue
        for k in kunci:
            f = d / f"{k}.md"
            if f.is_file():
                potong.append(f"### panduan {k}\n" + f.read_text()[:1200].strip())
    return "\n\n".join(potong)


def seeds(tech: str) -> list[str]:
    out: list[str] = []
    for k in _kunci(tech):
        out += list(SEED.get(k, ()))
    return list(dict.fromkeys(out))


def tech_of(kepala: str) -> str:
    """Tebak teknologi dari header respons."""
    low = (kepala or "").lower()
    kunci = [k for k, v in ALIAS.items() if any(a in low for a in v)]
    return ",".join(kunci)
