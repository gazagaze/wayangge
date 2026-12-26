"""Parallel runner untuk probe/tool. Add-on, tidak mengubah loop.py."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable


@dataclass
class Job:
    name: str
    fn: Callable[[], Awaitable[Any]]
    timeout: float = 30.0
    meta: dict = field(default_factory=dict)


@dataclass
class Result:
    name: str
    ok: bool
    value: Any = None
    error: str = ""
    elapsed: float = 0.0
    meta: dict = field(default_factory=dict)


async def _run_one(job: Job) -> Result:
    import time
    t0 = time.monotonic()
    try:
        value = await asyncio.wait_for(job.fn(), timeout=job.timeout)
        return Result(job.name, True, value=value,
                      elapsed=time.monotonic() - t0, meta=job.meta)
    except asyncio.TimeoutError:
        return Result(job.name, False, error=f"timeout {job.timeout}s",
                      elapsed=time.monotonic() - t0, meta=job.meta)
    except Exception as e:
        return Result(job.name, False, error=f"{type(e).__name__}: {e}",
                      elapsed=time.monotonic() - t0, meta=job.meta)


async def run_parallel(jobs: list[Job], max_concurrent: int = 4) -> list[Result]:
    """Jalankan semua job paralel dengan batas konkurensi. Urutan hasil = urutan job."""
    if not jobs:
        return []
    sem = asyncio.Semaphore(max(1, max_concurrent))

    async def wrapped(job: Job) -> Result:
        async with sem:
            return await _run_one(job)

    return await asyncio.gather(*(wrapped(j) for j in jobs))


def run_parallel_sync(jobs: list[Job], max_concurrent: int = 4) -> list[Result]:
    """Versi sync — panggil dari kode non-async."""
    return asyncio.run(run_parallel(jobs, max_concurrent))


def summarize(results: list[Result]) -> dict:
    ok = [r for r in results if r.ok]
    fail = [r for r in results if not r.ok]
    return {
        "total": len(results),
        "ok": len(ok),
        "fail": len(fail),
        "ok_names": [r.name for r in ok],
        "fail_names": [r.name for r in fail],
        "errors": {r.name: r.error for r in fail},
    }
