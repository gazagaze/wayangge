from __future__ import annotations

import asyncio
import contextlib
import time
import traceback
import uuid
from dataclasses import dataclass, field

from darkcode.config import Config

try:  # pragma: no cover - tergantung layout repo
    from darkcode.agent.agent import Agent
except ImportError:  # pragma: no cover
    from darkcode.agent.loop import Agent  # type: ignore[assignment]

TERMINAL = {"done", "error", "cancelled"}
LOG_LIMIT = 2000


def _push(queue: asyncio.Queue, event: dict) -> None:
    # Masuk ke queue tanpa pernah melempar QueueFull: buang yang paling lama.
    while True:
        try:
            queue.put_nowait(event)
            return
        except asyncio.QueueFull:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                return


@dataclass
class Job:
    task: str
    perm: str
    readonly: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    status: str = "queued"
    created: float = field(default_factory=time.time)
    finished: float = 0.0
    result: str = ""
    error: str = ""
    runner: asyncio.Task | None = None
    ui: QueueUI | None = None
    log: list[dict] = field(default_factory=list)
    subscribers: set[asyncio.Queue] = field(default_factory=set)

    def snapshot(self) -> dict:
        return {"id": self.id, "task": self.task, "perm": self.perm,
                "readonly": self.readonly, "status": self.status,
                "created": self.created, "finished": self.finished,
                "result": self.result, "error": self.error,
                "pending": sorted(self.ui.pending) if self.ui else []}

    def emit(self, event: dict) -> None:
        self.log.append(event)
        if len(self.log) > LOG_LIMIT:
            del self.log[:LOG_LIMIT // 2]
        for queue in list(self.subscribers):
            _push(queue, event)

    def subscribe(self) -> asyncio.Queue:
        # Klien yang telat tetap dapat riwayat, bukan cuma event baru.
        queue: asyncio.Queue = asyncio.Queue(maxsize=5000)
        for event in self.log:
            _push(queue, event)
        self.subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self.subscribers.discard(queue)


class QueueUI:
    # Dipakai juga oleh ToolContext.guard(), bukan cuma agent loop.
    def __init__(self, emit) -> None:
        self._emit = emit
        self.pending: dict[str, asyncio.Future] = {}

    def _send(self, kind: str, text: str, **extra: object) -> None:
        self._emit({"type": kind, "text": text, **extra})

    async def emit(self, kind: str, text: str) -> None:
        self._send(kind, text)

    def warn(self, text: str) -> None:
        self._send("warn", text)

    def info(self, text: str) -> None:
        self._send("info", text)

    def error(self, text: str) -> None:
        self._send("error", text)

    async def confirm(self, label: str) -> tuple[bool, bool]:
        cid = uuid.uuid4().hex[:8]
        future = asyncio.get_running_loop().create_future()
        self.pending[cid] = future
        self._send("confirm", label, id=cid)
        try:
            return await future
        finally:
            self.pending.pop(cid, None)

    def answer(self, cid: str, ok: bool, always: bool = False) -> bool:
        future = self.pending.get(cid)
        if future is None or future.done():
            return False
        future.set_result((ok, always))
        return True

    def cancel_all(self) -> None:
        for future in list(self.pending.values()):
            if not future.done():
                future.set_result((False, False))


class JobManager:
    def __init__(self, cfg: Config, concurrency: int = 2, ttl: float = 3600.0) -> None:
        self.cfg = cfg
        self.sem = asyncio.Semaphore(concurrency)
        self.jobs: dict[str, Job] = {}
        self.ttl = ttl

    def submit(self, task: str, perm: str, readonly: bool = False) -> Job:
        job = Job(task=task, perm="readonly" if readonly else perm, readonly=readonly)
        self.jobs[job.id] = job
        job.runner = asyncio.create_task(self._execute(job), name=f"job-{job.id}")
        job.runner.add_done_callback(lambda _t: self._prune_later(job))
        return job

    def _prune_later(self, job: Job) -> None:
        try:
            asyncio.get_running_loop().call_later(self.ttl, self.jobs.pop, job.id, None)
        except RuntimeError:  # pragma: no cover
            self.jobs.pop(job.id, None)

    async def _execute(self, job: Job) -> None:
        agent = None
        try:
            async with self.sem:
                job.status = "running"
                job.ui = QueueUI(job.emit)
                agent = Agent(self.cfg, job.ui)
                agent.ctx.perm = job.perm
                job.result = await agent.run(job.task)
                job.status = "done"
        except asyncio.CancelledError:
            job.status = "cancelled"
            raise
        except Exception as exc:
            job.error = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
            job.status = "error"
        finally:
            job.finished = time.time()
            if job.ui is not None:
                job.ui.cancel_all()
            if agent is not None:
                with contextlib.suppress(Exception):
                    await agent.close()
            job.emit({"type": "end", "status": job.status,
                      "result": job.result, "error": job.error})
            job.ui = None

    def cancel(self, job_id: str) -> bool:
        job = self.jobs.get(job_id)
        if not job or job.status in TERMINAL:
            return False
        if job.ui is not None:
            job.ui.cancel_all()
        if job.runner is None or job.runner.done():
            job.status = "cancelled"
            job.finished = time.time()
            job.emit({"type": "end", "status": "cancelled",
                      "result": job.result, "error": job.error})
            return True
        job.runner.cancel()
        return True

    async def shutdown(self) -> None:
        for job in list(self.jobs.values()):
            if job.runner and not job.runner.done():
                job.runner.cancel()
        await asyncio.gather(*(j.runner for j in self.jobs.values() if j.runner),
                             return_exceptions=True)
