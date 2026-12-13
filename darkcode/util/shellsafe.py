import shlex
from pathlib import Path


def split(cmd: str) -> list[str]:
    return shlex.split(cmd, posix=True)


def inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False
