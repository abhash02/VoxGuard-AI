import asyncio
import base64
import csv
import io
import json
import logging
import os
import secrets
import tempfile
from collections import Counter
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import JSON, Column, MetaData, String, Table, create_engine, delete, select
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool

load_dotenv()
from ml.audio import LIMIT, MAX_BYTES, InvalidAudio
from ml.detector import FAKE, POOR, REAL, UNKNOWN, engine
from ml.runtime_memory import HOSTED, release_hosted_memory

from .report import report
from .service import analyze

db = create_engine("sqlite:///" + os.getenv("VOX_DB", "voxguard.sqlite"))
metadata = MetaData()
records = Table(
    "analyses",
    metadata,
    Column("id", String, primary_key=True),
    Column("created", String, index=True),
    Column("summary", JSON),
    Column("detail", JSON),
)
logging.basicConfig(level=logging.INFO)


class Status(BaseModel):
    name: str
    version: str
    available: bool
    calibrated: bool
    message: str
    threshold: float
    margin: float


class Summary(BaseModel):
    id: str
    created: str
    filename: str
    duration: float
    prediction: str
    score: float | None
    model: Status
    elapsed: float
    size: int
    rate: int
    channels: int


class Result(Summary):
    quality: dict
    segments: list[dict]
    visual: dict
    sensitivity: dict | None
    pdf: str | None = None


@asynccontextmanager
async def lifespan(app):
    metadata.create_all(db)
    app.state.slot = asyncio.Lock()
    app.state.active_job = None
    app.state.jobs = {}
    app.state.job_task = None
    app.state.analysis_executor = ThreadPoolExecutor(max_workers=1) if HOSTED else None
    try:
        if HOSTED:
            await asyncio.get_running_loop().run_in_executor(app.state.analysis_executor, engine.load)
            release_hosted_memory(collect=True)
        else:
            await asyncio.to_thread(engine.load)
        yield
    finally:
        if app.state.job_task is not None:
            await app.state.job_task
        for job in app.state.jobs.values():
            job["directory"].cleanup()
        if app.state.analysis_executor is not None:
            app.state.analysis_executor.shutdown(wait=True)
        db.dispose()


app = FastAPI(title="VoxGuard AI", version="1.0", lifespan=lifespan)
origins = os.getenv("VOX_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-Vox-Job-Token"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver", "voxguard-ai-6hbj.onrender.com"])


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method in ("POST", "DELETE"):
        origin = request.headers.get("origin")
        if origin and origin not in origins + [str(request.base_url).rstrip("/")]:
            return JSONResponse({"detail": "Untrusted origin"}, 403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        count = 2 if request.url.path in ("/api/compare", "/api/jobs") else 1
        if (
            not size.isdigit()
            or int(size) > count * MAX_BYTES + 65536
            or "transfer-encoding" in request.headers
        ):
            return JSONResponse({"detail": "Missing or excessive upload size."}, 413)
        if request.app.state.slot.locked() or request.app.state.active_job is not None:
            return JSONResponse({"detail": "Another analysis is running. Retry shortly."}, 429)
        async with request.app.state.slot:
            try:
                return await call_next(request)
            finally:
                if HOSTED:
                    release_hosted_memory(collect=True)
    return await call_next(request)


@app.exception_handler(InvalidAudio)
async def invalid(_, exc):
    return JSONResponse({"detail": str(exc)}, 422)


@app.exception_handler(Exception)
async def failure(_, exc):
    logging.error("Request failed (%s)", type(exc).__name__)
    return JSONResponse(
        {"detail": "Processing failed. Check server dependencies or try another recording."}, 500
    )


@app.get("/api/health")
def health():
    return {"ok": True, "max_bytes": MAX_BYTES, "max_seconds": LIMIT}


@app.get("/api/model/status")
def status() -> Status:
    return engine.status()


@app.get("/api/models")
def models() -> list[Status]:
    return [engine.status()]


def process(files, save, explain):
    if explain and os.getenv('RENDER') == 'true':
              raise HTTPException(400, 'Hosted analysis requires occlusion sensitivity off in Settings.')
    results = []
    for f in files:
        try:
            data = f.file.read(MAX_BYTES + 1)
        finally:
            f.file.close()
        if len(data) > MAX_BYTES:
            raise HTTPException(413, "File too large")
        results.append(analyze(f.filename or "", data, explain))
    if save:
        with db.begin() as conn:
            conn.execute(
                records.insert(),
                [
                    dict(
                        id=r["id"],
                        created=r["created"],
                        summary=Summary(**r).model_dump(),
                        detail=r,
                    )
                    for r in results
                ],
            )
    else:
        for r in results:
            r["pdf"] = base64.b64encode(report(r)).decode()
    return results


def process_hosted(files, save, explain):
    release_hosted_memory(collect=True)
    try:
        return process(files, save, explain)
    finally:
        release_hosted_memory(collect=True)


async def run_analysis(files, save, explain):
    if HOSTED:
        return await asyncio.get_running_loop().run_in_executor(
            app.state.analysis_executor, partial(process_hosted, files, save, explain)
        )
    return await run_in_threadpool(process, files, save, explain)


@app.post("/api/analyze")
async def detect(file: UploadFile, save: bool = True, explain: bool = True) -> Result:
    return (await run_analysis([file], save, explain))[0]


@app.post("/api/compare")
async def compare(
    file: UploadFile, other: UploadFile, save: bool = True, explain: bool = True
) -> list[Result]:
    return await run_analysis([file, other], save, explain)


# A single bounded in-process job; no retained audio or permanent private results.
JOB_HEADERS = {"Cache-Control": "private, no-store"}
JOB_RETENTION_SECONDS = 900
MAX_COMPLETED_JOBS = 4


def forget_job(key):
    job = app.state.jobs.get(key)
    if job is not None and job["state"] in ("done", "failed"):
        app.state.jobs.pop(key, None)
        job["directory"].cleanup()


async def complete_job(key, job, entries, save, explain):
    files = []
    try:
        job["state"] = "running"
        for path, name in entries:
            files.append(UploadFile(file=path.open("rb"), filename=name))
        results = await run_analysis(files, save, explain)
        payload = {"state": "done", "result": [Result(**r).model_dump() for r in results]}
        job["result"].write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
        del payload, results
        job["state"] = "done"
    except (InvalidAudio, HTTPException) as exc:
        job["error"] = str(exc) if isinstance(exc, InvalidAudio) else str(exc.detail)
        job["state"] = "failed"
    except Exception:
        logging.exception("Background analysis failed")
        job["error"] = "Processing failed. Check server dependencies or try another recording."
        job["state"] = "failed"
    finally:
        for file in files:
            file.file.close()
        for path, _ in entries:
            path.unlink(missing_ok=True)
        app.state.active_job = None
        release_hosted_memory(collect=True)
        asyncio.get_running_loop().call_later(JOB_RETENTION_SECONDS, forget_job, key)


@app.post("/api/jobs", status_code=202)
async def start_job(file: UploadFile, other: UploadFile | None = None, save: bool = True, explain: bool = False):
    if not HOSTED:
        raise HTTPException(404, "Background analysis is available on hosted VoxGuard only.")
    if explain:
        raise HTTPException(400, "Hosted analysis requires occlusion sensitivity off in Settings.")
    if app.state.active_job is not None:
        raise HTTPException(429, "Another analysis is running. Retry shortly.")
    # Keep a bounded number of recent outputs on private temporary disk, not RAM.
    completed = [key for key, j in app.state.jobs.items() if j["state"] in ("done", "failed")]
    for key in completed[:-MAX_COMPLETED_JOBS + 1]:
        forget_job(key)
    key = uuid4().hex
    token = secrets.token_urlsafe(32)
    directory = tempfile.TemporaryDirectory(prefix="voxguard-job-")
    app.state.active_job = key
    entries = []
    try:
        for i, upload in enumerate([file] if other is None else [file, other]):
            path = Path(directory.name) / f"upload-{i}.bin"
            total = 0
            with path.open("wb") as target:
                while chunk := await upload.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise HTTPException(413, "File too large")
                    target.write(chunk)
            entries.append((path, upload.filename or ""))
            await upload.close()
        job = {"token": token, "state": "queued", "directory": directory,
               "result": Path(directory.name) / "result.json", "error": ""}
        app.state.jobs[key] = job
        app.state.job_task = asyncio.create_task(complete_job(key, job, entries, save, explain))
        return JSONResponse({"job_id": key, "token": token, "state": "queued"}, 202, headers=JOB_HEADERS)
    except BaseException:
        app.state.active_job = None
        app.state.jobs.pop(key, None)
        directory.cleanup()
        raise


@app.get("/api/jobs/{key}")
async def job_status(key: str, x_vox_job_token: str = Header(default="")):
    job = app.state.jobs.get(key)
    if job is None or not secrets.compare_digest(job["token"], x_vox_job_token):
        return JSONResponse({"detail": "Analysis expired or server restarted. Please upload again."}, 404, headers=JOB_HEADERS)
    if job["state"] == "done":
        return FileResponse(job["result"], media_type="application/json", headers=JOB_HEADERS)
    if job["state"] == "failed":
        return JSONResponse({"state": "failed", "detail": job["error"]}, headers=JOB_HEADERS)
    return JSONResponse({"state": job["state"]}, headers=JOB_HEADERS)


@app.get("/api/history")
def history() -> list[Summary]:
    with db.connect() as conn:
        return conn.scalars(select(records.c.summary).order_by(records.c.created.desc())).all()


@app.get("/api/history/{key}")
def detail(key: str) -> Result:
    with db.connect() as conn:
        row = conn.scalar(select(records.c.detail).where(records.c.id == key))
    if not row:
        raise HTTPException(404, "Analysis not found")
    return row


@app.delete("/api/history/{key}")
def remove(key: str):
    with db.begin() as conn:
        return {"deleted": conn.execute(delete(records).where(records.c.id == key)).rowcount}


@app.delete("/api/history")
def clear(confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Confirmation required")
    with db.begin() as conn:
        return {"deleted": conn.execute(delete(records)).rowcount}


@app.get("/api/report/{key}")
def pdf(key: str):
    d = detail(key)
    return Response(
        report(d),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="VoxGuard-{d["id"]}.pdf"'},
    )


@app.get("/api/export/csv")
def export():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "UTC",
            "File",
            "Result",
            "AI score",
            "Duration",
            "Model",
            "Version",
            "Processing seconds",
        ]
    )
    for d in history():
        name = d["filename"]
        if name.lstrip().startswith(("=", "+", "-", "@")):
            name = "'" + name
        writer.writerow(
            [
                d["id"],
                d["created"],
                name,
                d["prediction"],
                d["score"],
                d["duration"],
                d["model"]["name"],
                d["model"]["version"],
                d["elapsed"],
            ]
        )
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=VoxGuard.csv"},
    )


@app.get("/api/statistics")
def statistics():
    rows = history()
    counts = Counter(r["prediction"] for r in rows)
    dates = Counter(r["created"][:10] for r in rows)
    today = datetime.now(timezone.utc).date()
    activity = [str(today - timedelta(days=i)) for i in reversed(range(7))]
    return dict(
        total=len(rows),
        counts={k: counts[k] for k in (REAL, FAKE, UNKNOWN, POOR)},
        activity=[dict(date=k, count=dates[k]) for k in activity],
        recent=rows[:5],
    )


@app.get("/api/metrics")
def metrics():
    return [
        json.loads(p.read_text(encoding="utf8"))
        for p in sorted(
            Path("reports").glob("*/metrics.json"),
            key=lambda p: (p.parent.name != "pilot", p.parent.name),
        )
    ]


if Path("frontend/dist/index.html").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="ui")
