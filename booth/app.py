"""Local lab console. Only free, offline planners are exposed via HTTP."""

import json
import re
from pathlib import Path
from threading import BoundedSemaphore
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from .agent import run
from .browser import chromium
from .spec import Task

app = FastAPI(title="映检")
root = Path(".runs")
slots = BoundedSemaphore(2)


@app.get("/")
def index():
    return FileResponse(Path(__file__).with_name("site") / "index.html")


@app.post("/runs", status_code=201)
def create(task: Task, strategy: Literal["first", "solver"] = "solver"):
    if not slots.acquire(blocking=False):
        raise HTTPException(429, "有两项测试正在运行，请稍后重试")
    try:
        key = uuid4().hex
        with chromium() as browser:
            result = run(browser, task, root / key, strategy)
        return {"id": key, **result}
    finally:
        slots.release()


@app.get("/runs")
def history():
    files = sorted(
        root.glob("[a-f0-9]" * 32 + "/report.json"),
        key=lambda f: f.stat().st_mtime,
        reverse=True,
    )
    data = []
    for f in files[:30]:
        r = json.loads(f.read_text(encoding="utf8"))
        data.append(
            dict(
                id=f.parent.name,
                **{k: r[k] for k in ("goal", "strategy", "verdict", "task")},
            )
        )
    return data


@app.get("/runs/{key}/{file}")
def artifact(key: str, file: str):
    if not re.fullmatch("[a-f0-9]{32}", key) or not re.fullmatch(
        r"report\.json|(?:final|[0-9]{1,2})\.png", file
    ):
        raise HTTPException(404)
    path = root / key / file
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path)
