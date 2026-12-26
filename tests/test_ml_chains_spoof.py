"""Test add-on: chains_spoof — cakupan spoofing (web/API)."""
from __future__ import annotations

from darkcode.ml.enhance import chains_spoof


def test_spoof_has_header():
    for n in ("spoof_header", "spoof_xforwarded_for", "spoof_xrealip",
              "spoof_forwarded", "spoof_host", "spoof_origin",
              "spoof_referer", "spoof_useragent", "spoof_client_ip"):
        assert n in chains_spoof.SPOOF_CHAINS, f"{n} tidak ada"


def test_spoof_has_origin_cdn():
    for n in ("spoof_origin_ip", "spoof_cdn_origin", "spoof_cf_origin"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_has_email():
    for n in ("spoof_email", "spoof_reset_email", "spoof_from_header",
              "spoof_spf", "spoof_dkim", "spoof_dmarc"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_has_dns():
    for n in ("spoof_dns", "spoof_dns_rebind", "spoof_dns_history"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_has_smuggle():
    for n in ("spoof_smuggle", "spoof_clte", "spoof_h2"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_has_method():
    for n in ("spoof_method", "spoof_verb"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_has_cookie_session():
    for n in ("spoof_cookie", "spoof_session"):
        assert n in chains_spoof.SPOOF_CHAINS


def test_spoof_no_arp_no_ip_ddos_no_mac():
    # Pastikan tidak ada network-layer attack yang ilegal
    names = chains_spoof.all_spoofs()
    assert not any("arp" in n.lower() for n in names)
    assert not any("ddos" in n.lower() for n in names)
    assert not any("mac" in n.lower() for n in names)


def test_chain_for_spoof():
    ch = chains_spoof.chain_for_spoof("spoof_header")
    assert ch.paths
    assert any("xforwarded" in " ".join(p) for p in ch.paths)


def test_chain_for_spoof_ctx_waf():
    ch = chains_spoof.chain_for_spoof("spoof_header", {"waf": True})
    assert any("waf" in " ".join(p) for p in ch.paths)


def test_spoofs_for_tech():
    s = chains_spoof.spoofs_for("wafed")
    assert "spoof_header" in s
    s2 = chains_spoof.spoofs_for("api")
    assert "spoof_method" in s2


def test_spoofs_for_ctx():
    s = chains_spoof.spoofs_for("api", {"waf": True, "auth": True})
    assert "spoof_header" in s
    assert "spoof_cookie" in s


def test_all_spoofs():
    names = chains_spoof.all_spoofs()
    assert len(names) >= 20
    assert "spoof_header" in names
