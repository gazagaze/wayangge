from __future__ import annotations
import os, dataclasses, yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config"

def _load_env() -> None:
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_env()

@dataclasses.dataclass
class Model:
    provider: str
    kind: str
    base_url: str
    api_key: str
    id: str
    ctx: int
    tags: set[str]
    cost_in: float
    cost_out: float

    @property
    def key(self) -> str:
        return f"{self.provider}/{self.id}"

@dataclasses.dataclass
class Budget:
    max_usd_per_day: float = 20.0
    max_tokens_per_task: int = 120_000
    max_steps: int = 25
    wall_clock_s: int = 900

@dataclasses.dataclass
class Policy:
    allow_shell: bool
    allow_network: bool
    allow_fs_read: bool
    allow_fs_write: bool
    allow_proc: bool
    allow_pkg: bool
    allow_docker: bool
    allow_clipboard: bool
    write_scope: str
    fs_root: str
    workdir: str
    timeout_s: int
    max_output_chars: int
    self_review: bool
    patch_apply_threshold: float
    distill: bool
    web_enabled: bool
    web_max_pages: int
    skill_min_score: float
    lesson_min_score: float
    decay_per_day: float
    prune_below: float
    auth_header: str
    allow_inbound_instruct: bool
    grow_interval_s: int
    autotask: bool

def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default) if name else default

def load_models(path: Path | None = None):
    path = path or CFG / "models.yaml"
    raw = yaml.safe_load(path.read_text()) or {}
    budget = Budget(**{k: v for k, v in (raw.get("budget") or {}).items()
                       if k in Budget.__dataclass_fields__})
    models: dict[str, Model] = {}
    for pname, p in (raw.get("providers") or {}).items():
        key = _env(p.get("api_key_env", ""), p.get("api_key", ""))
        base = p["base_url"].rstrip("/")
        for m in p["models"]:
            mod = Model(provider=pname, kind=p["kind"], base_url=base, api_key=key,
                        id=m["id"], ctx=int(m.get("ctx", 8192)),
                        tags=set(m.get("tags", [])),
                        cost_in=float(m.get("cost_in", 0.0)),
                        cost_out=float(m.get("cost_out", 0.0)))
            models[mod.key] = mod
    return models, budget

def load_policy(path: Path | None = None) -> Policy:
    path = path or CFG / "policy.yaml"
    raw = yaml.safe_load(path.read_text())
    ex, au, le, pe, gr = raw["exec"], raw["autonomy"], raw["learning"], raw["peers"], raw["grow"]
    return Policy(
        allow_shell=ex["allow_shell"], allow_network=ex["allow_network"],
        allow_fs_read=ex["allow_fs_read"], allow_fs_write=ex["allow_fs_write"],
        allow_proc=ex["allow_proc"], allow_pkg=ex["allow_pkg"],
        allow_docker=ex["allow_docker"], allow_clipboard=ex["allow_clipboard"],
        write_scope=ex["write_scope"],
        fs_root=os.path.expanduser(ex["fs_root"]),
        workdir=str(ROOT / ex.get("workdir", "workspace")),
        timeout_s=ex["timeout_s"], max_output_chars=ex["max_output_chars"],
        self_review=au["self_review"],
        patch_apply_threshold=au["patch_apply_threshold"],
        distill=au["distill"], web_enabled=au["web_enabled"],
        web_max_pages=au["web_max_pages"],
        skill_min_score=le["skill_min_score"], lesson_min_score=le["lesson_min_score"],
        decay_per_day=le["decay_per_day"], prune_below=le["prune_below"],
        auth_header=pe["auth_header"],
        allow_inbound_instruct=pe["allow_inbound_instruct"],
        grow_interval_s=gr["interval_s"], autotask=gr["autotask"])
