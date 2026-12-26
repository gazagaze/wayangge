from __future__ import annotations

import asyncio
import json
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from darkcode import __version__
from darkcode.config import Config
from darkcode.server.jobs import TERMINAL, Job, JobManager


class AnswerIn(BaseModel):
    confirm_id: str
    ok: bool = True
    always: bool = False


class SubmitIn(BaseModel):
    task: str = Field(min_length=1)
    perm: str | None = None
    readonly: bool = False


def _job(manager: JobManager, job_id: str) -> Job:
    job = manager.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job tidak ada")
    return job


async def _sse(job: Job) -> AsyncIterator[str]:
    queue = job.subscribe()
    yield f"data: {json.dumps({'type': 'snapshot', **job.snapshot()})}\n\n"
    try:
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15)
            except TimeoutError:
                if job.status in TERMINAL and queue.empty():
                    return
                yield ": ping\n\n"
                continue
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("type") == "end":
                return
    finally:
        job.unsubscribe(queue)


def create_app(cfg: Config, token: str = "", concurrency: int = 2,
               job_ttl: float = 3600.0) -> FastAPI:
    manager = JobManager(cfg, concurrency=concurrency, ttl=job_ttl)

    def auth(x_token: str = Header(default="")) -> None:
        if token and not secrets.compare_digest(x_token, token):
            raise HTTPException(status_code=401, detail="token salah")

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        from darkcode.ml import core
        core.init_db()
        try:
            yield
        finally:
            await manager.shutdown()

    app = FastAPI(title="darkcode", version=__version__, lifespan=lifespan)
    app.state.manager = manager

    @app.get("/health")
    async def health() -> dict:
        return {"ok": True, "version": __version__}

    @app.post("/jobs", dependencies=[Depends(auth)], status_code=202)
    async def submit(body: SubmitIn) -> dict:
        perm = body.perm or getattr(cfg, "permissions", None) or "auto"
        return manager.submit(body.task, perm, readonly=body.readonly).snapshot()

    @app.get("/jobs", dependencies=[Depends(auth)])
    async def list_jobs() -> list[dict]:
        return [j.snapshot() for j in manager.jobs.values()]

    @app.get("/jobs/{job_id}", dependencies=[Depends(auth)])
    async def get_job(job_id: str) -> dict:
        return _job(manager, job_id).snapshot()

    @app.post("/jobs/{job_id}/cancel", dependencies=[Depends(auth)])
    async def cancel(job_id: str) -> dict:
        job = _job(manager, job_id)
        if not manager.cancel(job_id):
            raise HTTPException(status_code=409, detail=f"tidak bisa cancel (status {job.status})")
        return {"ok": True, "id": job_id}

    @app.post("/jobs/{job_id}/answer", dependencies=[Depends(auth)])
    async def answer(job_id: str, body: AnswerIn) -> dict:
        job = _job(manager, job_id)
        if job.ui is None:
            raise HTTPException(status_code=409, detail=f"job tidak menunggu (status {job.status})")
        if not job.ui.answer(body.confirm_id, body.ok, body.always):
            raise HTTPException(status_code=404, detail="confirm tidak ada atau sudah dijawab")
        return {"ok": True}

    @app.get("/jobs/{job_id}/events", dependencies=[Depends(auth)])
    async def events(job_id: str) -> StreamingResponse:
        return StreamingResponse(
            _sse(_job(manager, job_id)),
            media_type="text/event-stream",
            headers={"cache-control": "no-cache", "x-accel-buffering": "no"},
        )

    return app
