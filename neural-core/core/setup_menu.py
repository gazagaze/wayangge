from __future__ import annotations
import json, os, re
from pathlib import Path
import yaml
from .catalog import CATALOG

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "models.yaml"
ENV = ROOT / ".env"
MAX = 20

KINDS = ("openai_compat", "anthropic", "gemini")
ALLOWED = {"code", "reasoning", "tools", "fast", "cheap", "long_context", "local", "free", "any"}
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,30}$")

DEFAULT_BUDGET = {"max_usd_per_day": 20.0, "max_tokens_per_task": 120000,
                  "max_steps": 25, "wall_clock_s": 900}

class State:
    def __init__(self):
        self.budget = dict(DEFAULT_BUDGET)
        self.selected: list[str] = []
        self.custom: dict[str, dict] = {}
        self.keys: dict[str, str] = {}

    @property
    def total(self) -> int:
        return len(self.selected) + len(self.custom)

def load_env(st: State):
    if not ENV.exists():
        return
    for line in ENV.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        st.keys[k.strip()] = v.strip().strip('"').strip("'")

def load(st: State):
    load_env(st)
    if not CFG.exists():
        return
    raw = yaml.safe_load(CFG.read_text()) or {}
    st.budget.update({k: v for k, v in (raw.get("budget") or {}).items()
                      if k in DEFAULT_BUDGET})
    for name, block in (raw.get("providers") or {}).items():
        if name in CATALOG and "label" not in block:
            st.selected.append(name)
        else:
            st.custom[name] = block

def entries(st: State):
    return [(n, CATALOG[n]) for n in st.selected] + \
           [(n, b) for n, b in st.custom.items()]

def render(st: State):
    es = entries(st)
    total_models = sum(len(b["models"]) for _, b in es)
    print("\n" + "=" * 72)
    print(f" neural-core  ·  setup        [{st.total}/{MAX} provider · {total_models} model]")
    print("=" * 72)
    for i, (name, b) in enumerate(es, 1):
        ke = b.get("api_key_env")
        status = "lokal" if not ke else ("key:ok" if st.keys.get(ke) else "key:-")
        print(f" [x] {i:2d}. {name:14s} {str(b.get('label') or '(custom)')[:28]:28s} {status}")
        for j, m in enumerate(b["models"], 1):
            print(f"        {j}) {m['id']}  ctx={m['ctx']}  tags={','.join(m['tags'])}")
    for i, (name, b) in enumerate(es, 1):
        pass
    off = [(i, n) for i, (n, _) in enumerate(es, 1)]
    print("-" * 72)
    print(" a<nomor> pasang/lepas · k<nomor> key · c provider custom")
    print(" m<nomor> model custom · x<nomor> <i> hapus model · e<nomor> edit")
    print(" s simpan · q keluar")

def pick(es, idx):
    if not idx.isdigit() or not (1 <= int(idx) <= len(es)):
        print(" nomor di luar daftar")
        return None
    return es[int(idx) - 1]

def ensure_custom(st: State, name: str) -> dict:
    if name in st.custom:
        return st.custom[name]
    block = dict(CATALOG[name])
    block["models"] = [dict(m) for m in block["models"]]
    st.custom[name] = block
    if name in st.selected:
        st.selected.remove(name)
    return block

def toggle(st: State, es, idx: str):
    hit = pick(es, idx)
    if not hit:
        return
    name, _ = hit
    if name in st.custom:
        st.custom.pop(name)
        print(f" lepas custom: {name}")
        return
    if name in st.selected:
        st.selected.remove(name)
        print(f" lepas: {name}")
        return
    if st.total >= MAX:
        print(f" batas {MAX} provider penuh, lepas dulu")
        return
    st.selected.append(name)
    ke = CATALOG[name].get("api_key_env")
    if ke:
        v = input(f" API key {name} (kosong = nanti): ").strip()
        if v:
            st.keys[ke] = v
    print(f" pasang: {name}")

def setkey(st: State, es, idx: str):
    hit = pick(es, idx)
    if not hit:
        return
    name, b = hit
    ke = b.get("api_key_env")
    if not ke:
        print(f" {name} lokal, tanpa key")
        return
    v = input(f" {ke} = ").strip()
    if v:
        st.keys[ke] = v
        print(" tersimpan di sesi")
    else:
        print(" dilewati")

def _ask_model(block: dict, name: str):
    mid = input(" model id: ").strip()
    if not mid:
        return False
    ctx = input(" ctx token [32768]: ").strip() or "32768"
    if not ctx.isdigit():
        print(" ctx harus angka")
        return False
    tags = input(" tags (koma) [any]: ").strip() or "any"
    tl = [t.strip() for t in tags.split(",") if t.strip()]
    bad = [t for t in tl if t not in ALLOWED]
    if bad:
        print(f" tag tak dikenal: {', '.join(bad)} — pakai: {', '.join(sorted(ALLOWED))}")
        return False
    block["models"].append({"id": mid, "ctx": int(ctx), "tags": tl})
    print(f" model {mid} ditambahkan ke {name}")
    return True

def add_model(st: State, es, idx: str):
    hit = pick(es, idx)
    if not hit:
        return
    name, _ = hit
    _ask_model(ensure_custom(st, name), name)

def del_model(st: State, es, idx: str, midx: str):
    hit = pick(es, idx)
    if not hit:
        return
    name, _ = hit
    block = ensure_custom(st, name)
    if not midx.isdigit() or not (1 <= int(midx) <= len(block["models"])):
        print(" indeks model salah")
        return
    if len(block["models"]) == 1:
        print(" sisakan minimal satu model")
        return
    gone = block["models"].pop(int(midx) - 1)
    print(f" hapus model {gone['id']} dari {name}")

def edit(st: State, es, idx: str):
    hit = pick(es, idx)
    if not hit:
        return
    name, _ = hit
    block = ensure_custom(st, name)
    print(f" edit {name} — kosongkan untuk mempertahankan")
    lab = input(f" label [{block.get('label','')}]: ").strip()
    if lab:
        block["label"] = lab
    kind = input(f" kind [{block['kind']}] ({'/'.join(KINDS)}): ").strip()
    if kind:
        if kind not in KINDS:
            print(f" kind harus salah satu: {', '.join(KINDS)}")
            return
        block["kind"] = kind
    url = input(f" base_url [{block['base_url']}]: ").strip()
    if url:
        if not url.startswith("http"):
            print(" base_url harus mulai http")
            return
        block["base_url"] = url
    ke = input(f" api_key_env [{block.get('api_key_env','')}]: ").strip()
    if ke:
        block["api_key_env"] = ke
    print(" tersimpan di sesi")

def add_provider(st: State):
    if st.total >= MAX:
        print(f" batas {MAX} provider penuh")
        return
    name = input(" nama provider (a-z 0-9 _ -): ").strip().lower()
    if not NAME_RE.match(name):
        print(" nama tidak valid")
        return
    if name in CATALOG or name in st.custom:
        print(" nama sudah dipakai")
        return
    kind = input(f" kind [{KINDS[0]}]: ").strip() or KINDS[0]
    if kind not in KINDS:
        print(f" kind harus: {', '.join(KINDS)}")
        return
    url = input(" base_url: ").strip()
    if not url.startswith("http"):
        print(" base_url harus mulai http")
        return
    label = input(" label (bebas): ").strip()
    ke = input(" api_key_env (kosong = lokal): ").strip()
    block = {"label": label or name, "kind": kind, "base_url": url,
             "api_key_env": ke, "models": []}
    while True:
        if _ask_model(block, name):
            lagi = input(" tambah model lain? [y/N]: ").strip().lower()
            if lagi != "y":
                break
        elif block["models"]:
            break
        elif input(" ulangi? [Y/n]: ").strip().lower() == "n":
            break
    if not block["models"]:
        print(" batal, tanpa model")
        return
    st.custom[name] = block
    if ke:
        v = input(f" {ke} = (kosong = nanti): ").strip()
        if v:
            st.keys[ke] = v
    print(f" provider custom ditambah: {name}")

def save(st: State) -> bool:
    if st.total == 0:
        print(" minimal satu provider")
        return False
    provs = {n: CATALOG[n] for n in st.selected}
    provs.update(st.custom)
    out = ["# dibuat oleh setup_menu · batas 20 provider", "budget:"]
    out += [f"  {k}: {v}" for k, v in st.budget.items()]
    out += ["", "providers:"]
    for n, b in provs.items():
        out += [f"  {n}:", f"    label: {json.dumps(b.get('label') or n)}",
                f"    kind: {b['kind']}", f"    base_url: {json.dumps(b['base_url'])}"]
        if b.get("api_key_env"):
            out.append(f"    api_key_env: {json.dumps(b['api_key_env'])}")
        out.append("    models:")
        for m in b["models"]:
            out += [f"      - id: {json.dumps(m['id'])}", f"        ctx: {m['ctx']}",
                    f"        tags: [{', '.join(m['tags'])}]"]
            if m.get("cost_in") is not None:
                out.append(f"        cost_in: {m['cost_in']}")
            if m.get("cost_out") is not None:
                out.append(f"        cost_out: {m['cost_out']}")
    CFG.parent.mkdir(parents=True, exist_ok=True)
    CFG.write_text("\n".join(out) + "\n")
    env = ["# kunci provider · jangan di-commit"]
    for n, b in provs.items():
        ke = b.get("api_key_env")
        if ke and st.keys.get(ke):
            env.append(f"{ke}={st.keys[ke]}")
    ENV.write_text("\n".join(env) + "\n")
    os.chmod(ENV, 0o600)
    print(f"\n tersimpan: {CFG}  ({st.total} provider)")
    print(f" kunci    : {ENV}  (mode 600)")
    print("\n lanjut: python3 check.py && ./run.sh \"tes\"")
    return True

def main():
    st = State()
    load(st)
    print(" nomor = pasang/lepas. c/m/e/x untuk provider dan model custom.")
    while True:
        render(st)
        try:
            parts = input("\n > ").strip().split()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]
        es = entries(st)
        if cmd in ("q", "keluar"):
            print(" keluar tanpa simpan")
            return
        if cmd in ("s", "simpan"):
            if save(st):
                return
        elif cmd == "c":
            add_provider(st)
        elif cmd == "k" and args:
            setkey(st, es, args[0])
        elif cmd == "m" and args:
            add_model(st, es, args[0])
        elif cmd == "x" and len(args) == 2:
            del_model(st, es, args[0], args[1])
        elif cmd == "e" and args:
            edit(st, es, args[0])
        elif cmd.isdigit():
            toggle(st, es, cmd)
        else:
            print(" perintah tak dikenal")

if __name__ == "__main__":
    main()
