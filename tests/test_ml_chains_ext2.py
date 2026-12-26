"""Test add-on: chains_ext2 — captcha, rate-limit, bypass lanjutan."""
from __future__ import annotations

from darkcode.ml.enhance import chains_ext2


def test_ext2_has_captcha():
    for n in ("captcha_bypass", "captcha_recaptcha", "captcha_hcaptcha",
              "captcha_turnstile", "captcha_image", "captcha_audio",
              "captcha_logic"):
        assert n in chains_ext2.EXT2_CHAINS, f"{n} tidak ada"


def test_ext2_has_rate_limit_not_ddos():
    # Pastikan tidak ada key 'ddos' — hanya rate_limit_test (defensive)
    assert "ddos" not in chains_ext2.EXT2_CHAINS
    assert "rate_limit_test" in chains_ext2.EXT2_CHAINS
    assert "rate_limit_bypass" in chains_ext2.EXT2_CHAINS


def test_ext2_has_anti_bot():
    for n in ("anubis_pow", "cloudflare_turnstile", "bot_detection"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_encoding():
    for n in ("double_encode", "unicode_bypass", "homoglyph", "utf16_bypass"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_header_bypass():
    for n in ("xforwarded_bypass", "method_override", "verb_tampering"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_session():
    for n in ("session_fixation", "cookie_tamper", "jwt_none", "jwt_confusion"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_upload_bypass():
    for n in ("upload_bypass", "mime_tamper", "double_extension"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_ssrf_bypass():
    for n in ("ssrf_bypass", "ssrf_cloud_metadata"):
        assert n in chains_ext2.EXT2_CHAINS


def test_ext2_has_xss_sqli_lfi_rce_bypass():
    for n in ("xss_bypass", "xss_waf_bypass", "sqli_bypass", "sqli_waf_bypass",
              "lfi_bypass", "rce_bypass"):
        assert n in chains_ext2.EXT2_CHAINS


def test_chain_for_ext2():
    ch = chains_ext2.chain_for("captcha_recaptcha")
    assert ch.paths
    assert any("recaptcha" in " ".join(p) for p in ch.paths)


def test_chain_for_ctx_captcha():
    ch = chains_ext2.chain_for("captcha_bypass", {"captcha": True})
    assert any("captcha_solve" in " ".join(p) for p in ch.paths)


def test_for_ctx_captcha():
    names = chains_ext2.for_ctx({"captcha": True})
    assert "captcha_bypass" in names
    assert "captcha_recaptcha" in names


def test_for_ctx_rate_limited():
    names = chains_ext2.for_ctx({"rate_limited": True})
    assert "rate_limit_test" in names
    assert "rate_limit_bypass" in names


def test_all_names():
    names = chains_ext2.all_names()
    assert len(names) >= 30
    assert "captcha_bypass" in names
    assert "rate_limit_test" in names
