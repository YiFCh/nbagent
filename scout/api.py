import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response

from . import store
from .core import Brief
from .report import export


@asynccontextmanager
async def life(app):
    store.init()
    yield


app = FastAPI(title="岗位研究助手 · 私有教学环境", lifespan=life)


def bus():
    import redis

    return redis.Redis.from_url(
        os.environ["SCOUT_REDIS"], socket_timeout=2, socket_connect_timeout=2
    )


@app.post("/batches", status_code=202)
def enqueue(brief: Brief):
    try:
        key = store.submit(brief)
    except ValueError:
        raise HTTPException(422, "没有匹配城市") from None
    if os.getenv("SCOUT_REDIS"):
        import redis

        try:
            bus().lpush("scout:wake", "1")
        except redis.RedisError:
            pass
    return {"id": key}


@app.get("/batches/{key}")
def read(key: str):
    try:
        result = store.status(key)
    except KeyError:
        raise HTTPException(404) from None
    if result["mode"] != "local":
        raise HTTPException(404)
    return result


@app.get("/batches/{key}/jobs.xlsx")
def download(key: str):
    try:
        data = export(read(key))
    except ValueError:
        raise HTTPException(409, "批次未完成") from None
    return Response(
        data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=jobs.xlsx"},
    )


def worker():
    store.init()
    while True:
        key = store.queued()
        if key:
            store.work(key, 1)
        elif os.getenv("SCOUT_REDIS"):
            import redis

            try:
                bus().brpop("scout:wake", timeout=1)
            except redis.RedisError:
                time.sleep(1)
        else:
            time.sleep(0.5)


if __name__ == "__main__":
    worker()
