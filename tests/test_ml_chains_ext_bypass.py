"""Test add-on: chains_ext + chains_bypass."""
from __future__ import annotations

from darkcode.ml.enhance import chains_bypass, chains_ext, fallback


def test_ext_covers_more_than_default():
    ext = set(chains_ext.CHAINS_EXT)
    default = set(fallback.DEFAULT_CHAINS)
    assert len(ext) > len(default)
    for v in ("nosql", "ssti", "xxe", "deser", "crlf", "ldap", "xpath",
              "log4shell", "oauth", "saml", "otp", "resetpoison",
              "sessionfix", "csrf", "token", "redirect", "api",
              "massassign", "param", "swagger", "fuzz", "waf", "smuggle",
              "cache", "hostheader", "hpp", "method", "proto", "blob",
              "cors", "secret", "race", "websocket", "dangling",
              "takeover", "actuator", "smtp", "wp", "ci",
              "rpc_methods", "rpc_admin", "rpc_leak", "rpc_cors",
              "rpc_batch", "rpc_ratelimit", "rpc_ws",
              "port_scan", "content_discovery", "crawl", "api_discovery",
              "fingerprint"):
        assert v in ext, f"{v} tidak ada di CHAINS_EXT"


def test_ext_chain_for():
    ch = chains_ext.chain_for("nosql")
    assert ch.paths
    assert any("nosql" in " ".join(p) for p in ch.paths)


def test_ext_all_vulns():
    v = chains_ext.all_vulns()
    assert "sqli" in v and "nosql" in v
    assert len(v) >= 50


def test_bypass_chains_exist():
    for name in ("bypass_waf", "bypass_filter", "bypass_encoding",
                 "bypass_path", "bypass_auth", "bypass_jwt",
                 "bypass_ratelimit", "bypass_captcha", "bypass_anubis",
                 "bypass_traversal", "bypass_dotdot", "bypass_unicode",
                 "bypass_null_byte", "bypass_case", "bypass_comment",
                 "bypass_cloudflare", "bypass_akamai", "bypass_imperva",
                 "bypass_2fa", "bypass_cors", "bypass_csrf", "bypass"):
        assert name in chains_bypass.BYPASS_CHAINS, f"{name} tidak ada"


def test_bypass_chain_for():
    ch = chains_bypass.chain_for_bypass("bypass_waf")
    assert ch.paths
    assert any("evade" in " ".join(p) for p in ch.paths)


def test_bypasses_for_tech():
    b = chains_bypass.bypasses_for("php")
    assert "bypass_filter" in b
    b2 = chains_bypass.bypasses_for("idp")
    assert "bypass_jwt" in b2


def test_all_bypasses():
    b = chains_bypass.all_bypasses()
    assert len(b) >= 20
    assert "bypass_waf" in b
