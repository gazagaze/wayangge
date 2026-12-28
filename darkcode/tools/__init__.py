from darkcode.tools.base import (
    CTX,
    REGISTRY,
    ToolSpec,
    execute,
    get_ctx,
    registry,
    tool,
)

__all__ = ["CTX", "REGISTRY", "ToolSpec", "execute", "get_ctx", "registry", "tool"]

# Impor semua modul tool agar dekorator @tool tereksekusi dan REGISTRY terisi.
# Ditaruh SETELAH base diimpor supaya tidak circular.
from darkcode.tools import (  # noqa: F401
    bin,
    catalog,
    chain,
    compat,
    detain,
    evidence,
    exploit_chain,
    ext,
    fs,
    git,
    hack_bin,
    hack_crypto,
    hack_net,
    hack_payload,
    hack_recon,
    hack_target,
    hack_web,
    hunt,
    meta_model,
    mlbridge,
    pwn,
    python_exec,
    session,
    shell,
    shot,
    task,
    wayang,
    web,
)
