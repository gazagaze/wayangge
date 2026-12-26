from __future__ import annotations

import random

from darkcode.ml import core, features, policy, reward


def test_bucket_stabil():
    assert features.bucket("wordpress") == features.bucket("wordpress")
    assert features.bucket("wordpress").startswith("cms:")

def test_bucket_ctx_mengubah():
    assert features.bucket("php") != features.bucket("php", {"waf": True})

def test_reward_tangga():
    assert reward.reward(1, 0) == reward.R_ERROR
    assert reward.reward(0, 0) == reward.R_CLEAN
    assert reward.reward(0, 3) == reward.R_UNVERIFIED
    assert reward.reward(0, 3, verified=True) == reward.R_VERIFIED
    assert reward.reward(0, 3, verified=True, duplicate=True) == reward.R_VERIFIED * 0.5
    assert reward.reward(124, 0) == reward.R_TIMEOUT

def test_rank_seed_deterministik():
    assert core.rank("php", 5, seed=7) == core.rank("php", 5, seed=7)

def test_rank_panjang_dan_unik():
    r = core.rank("wordpress", 8, seed=1)
    assert len(r) == 8 and len(set(r)) == 8

def test_cold_arm_dipaksa_muncul():
    rows = {t: (1.0, 1.0, 50) for t in core.TOOLS[:10]}
    rows["sqli"] = (1.0, 1.0, 0)
    assert "sqli" in policy.rank(rows, 3, random.Random(0))

def test_sqli_dan_xss_terdaftar():
    assert "sqli" in core.TOOLS and "xss" in core.TOOLS

def test_record_bikin_baris():
    core.record("sqli", "php", 0, 1, verified=True)
    from darkcode.ml.core import db
    assert db().execute("SELECT COUNT(*) FROM arm WHERE tool='sqli'").fetchone()[0] >= 1

def test_floor_turun_saat_bucket_matang():
    assert policy.force_budget(0) == 1
    assert policy.force_budget(59) == 1
    assert policy.force_budget(60) == 0

def test_floor_pilih_arm_asing_bukan_prior():
    rows = {t: (3.0, 1.0, 40) for t in core.TOOLS[:10]}
    rows["sqli"] = (3.0, 1.0, 0)
    rows["xxe"] = (*policy.UNSUPPORTED, 0)
    out = policy.rank(rows, 5, random.Random(0), total_n=0, preferred={"sqli"})
    assert out[1] == "xxe"

def test_arm_asing_tidak_menenggelamkan_prior():
    rows = {t: (policy.UNSUPPORTED[0], policy.UNSUPPORTED[1], 0) for t in core.TOOLS}
    rows["sqli"] = (8.0, 1.0, 0)
    menang = sum(1 for s in range(200)
                 if policy.rank(rows, 1, random.Random(s), total_n=100)[0] == "sqli")
    assert menang > 160

def test_rank_prior_ikut_prior():
    assert core.rank_prior("wordpress", 3)[0] in ("sqli", "xss", "xssinject", "param", "fuzz")


def test_ctx_waf_ubah_prior():
    r = core.rank_prior("nginx", 5, ctx={"waf": True})
    assert "waf" in r or "cache" in r or "hostheader" in r

def test_ctx_numeric_prioritaskan_sqli():
    r = core.rank_prior("php", 5, ctx={"param_kind": "numeric"})
    assert "sqli" in r

def test_rank_dengan_ctx_deterministik():
    assert core.rank("php", 5, ctx={"waf": True}, seed=7) == \
           core.rank("php", 5, ctx={"waf": True}, seed=7)

def test_aux_difilter_dari_ranking():
    assert "run_command" in core.AUX
    assert "run_command" not in core.TECHNIQUES
    assert "sqli" in core.TECHNIQUES

def test_normalize_alias():
    assert core.normalize_tool("sh") == "run_command"
    assert core.normalize_tool("sqli") == "sqli"

def test_aux_tidak_muncul_di_rank():
    assert "run_command" not in core.rank("php", 40, seed=3)

def test_decay_setengah_per_dua_minggu():
    import time
    now = time.time()
    assert core._decay(None, now) == 1.0
    assert abs(core._decay(now - 14 * 86400, now) - 0.5) < 0.01
    assert core._decay(now - 28 * 86400, now) < 0.3



def test_baris_basi_tidak_mendominasi(tmp_path, monkeypatch):
    import time
    monkeypatch.setenv("WY_BANDIT_DB", str(tmp_path / "b.db"))
    core.init_db()
    now = time.time()
    bk = core.bucket("php")
    c = core.db()
    c.execute("INSERT OR REPLACE INTO arm(tool,bucket,a,b,n,updated_at,kind) "
              "VALUES('zzstale',?,1,41,40,?,'tech')", (bk, now - 60 * 86400))
    c.execute("INSERT OR REPLACE INTO arm(tool,bucket,a,b,n,updated_at,kind) "
              "VALUES('ssrf',?,21,1,20,?,'tech')", (bk, now))
    c.commit(); c.close()
    top = core.rank("php", 80, seed=5)
    assert "ssrf" in top
    assert "zzstale" in top
    assert top.index("zzstale") > top.index("ssrf")


def test_bucket_kasar_bukan_per_server():
    a = features.bucket("php", {"server": "nginx/1.18"})
    b = features.bucket("php", {"server": "Apache/2.4.52 (Ubuntu)"})
    assert a == b
    seen = {features.bucket(t) for t in ("php", "react", "iis", "graphql", "s3")}
    assert len(seen) == 5
