"""Shared SQL job queue. Lease owners alone can commit a checkpoint."""

import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from .agents import investigate
from .core import Job

VERSION = "1"


def pack(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True)


@contextmanager
def db():
    url = os.getenv("SCOUT_PG")
    if url:
        import psycopg
        from psycopg.rows import dict_row

        con = psycopg.connect(url, row_factory=dict_row)
    else:
        path = Path(os.getenv("SCOUT_DB", ".runs/scout.sqlite"))
        path.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(path, timeout=10)
        con.row_factory = sqlite3.Row
    try:
        with con:
            if not url:
                con.execute("BEGIN IMMEDIATE")

            def sql(q, *args):
                return con.execute(q.replace("?", "%s") if url else q, args)

            yield sql
    finally:
        con.close()


def init():
    with db() as q:
        q(
            "CREATE TABLE IF NOT EXISTS facts(profile TEXT, text TEXT, expires DOUBLE PRECISION, PRIMARY KEY(profile,text))"
        )
        q(
            "CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY, config TEXT NOT NULL, created DOUBLE PRECISION)"
        )
        q("""CREATE TABLE IF NOT EXISTS items(batch TEXT REFERENCES batches(id),id TEXT,job TEXT,
           state TEXT,lease TEXT,expires DOUBLE PRECISION,attempts INTEGER,result TEXT,PRIMARY KEY(batch,id))""")


def submit(brief, mode="local"):
    if mode not in ("local", "student", "model", "team"):
        raise ValueError("bad mode")
    jobs = [j for j in brief.jobs if not brief.cities or j.city in brief.cities]
    if not jobs:
        raise ValueError("no cities match")
    config = {"resume": brief.resume, "mode": mode, "version": VERSION}
    if mode == "student":
        config["revision"] = hashlib.sha256(
            Path("practice/mine.py").read_bytes()
        ).hexdigest()
    if mode in ("model", "team"):
        config.update(
            model=os.environ["NB_MODEL"],
            embedding=os.getenv("NB_EMBED"),
            base=os.getenv("NB_BASE"),
        )
    key = hashlib.sha256(
        pack([config, [j.model_dump() for j in jobs]]).encode()
    ).hexdigest()[:24]
    with db() as q:
        q(
            "INSERT INTO batches VALUES(?,?,?) ON CONFLICT DO NOTHING",
            key,
            pack(config),
            time.time(),
        )
        for job in jobs:
            q(
                "INSERT INTO items VALUES(?,?,?,'queued',NULL,0,0,NULL) ON CONFLICT DO NOTHING",
                key,
                job.id,
                job.model_dump_json(),
            )
    return key


def claim(key):
    now = time.time()
    with db() as q:
        config = q("SELECT config FROM batches WHERE id=?", key).fetchone()
        if not config:
            raise KeyError(key)
        config = json.loads(config["config"])
        if config["version"] != VERSION:
            raise ValueError("worker version mismatch")
        if config["mode"] in ("model", "team") and (
            os.getenv("NB_MODEL"),
            os.getenv("NB_EMBED"),
            os.getenv("NB_BASE"),
        ) != (config["model"], config["embedding"], config["base"]):
            raise ValueError("worker configuration mismatch")
        lock = " FOR UPDATE SKIP LOCKED" if os.getenv("SCOUT_PG") else ""
        row = q(
            """SELECT * FROM items WHERE batch=? AND
                (state='queued' OR (state='running' AND expires<=?)) ORDER BY id LIMIT 1"""
            + lock,
            key,
            now,
        ).fetchone()
        if not row:
            return None
        lease = uuid.uuid4().hex
        q(
            "UPDATE items SET state='running',lease=?,expires=?,attempts=attempts+1 WHERE batch=? AND id=?",
            lease,
            now + 300,
            key,
            row["id"],
        )
        return Job.model_validate_json(row["job"]), config, lease, row["attempts"] + 1


def commit(key, id, lease, result):
    with db() as q:
        return (
            q(
                """UPDATE items SET state=?,result=?,lease=NULL WHERE batch=? AND id=? AND state='running' AND lease=?""",
                "failed" if "error" in result else "done",
                pack(result),
                key,
                id,
                lease,
            ).rowcount
            == 1
        )


def retry(key):
    with db() as q:
        return q(
            "UPDATE items SET state='queued',result=NULL,attempts=0 WHERE batch=? AND state='failed'",
            key,
        ).rowcount


def work(key, limit=60):
    for _ in range(limit):
        item = claim(key)
        if not item:
            break
        job, config, lease, attempt = item
        start = time.monotonic()
        result = (
            investigate(job, config["resume"], config["mode"])
            if attempt <= 3
            else dict(id=job.id, error="LeaseLimit")
        )
        result.update(ms=round(1000 * (time.monotonic() - start)), attempt=attempt)
        commit(key, job.id, lease, result)


def status(key):
    with db() as q:
        rows = q(
            "SELECT state,id,result FROM items WHERE batch=? ORDER BY id", key
        ).fetchall()
        if not rows:
            raise KeyError(key)
        mode = json.loads(
            q("SELECT config FROM batches WHERE id=?", key).fetchone()["config"]
        )["mode"]
        return dict(
            batch=key,
            mode=mode,
            items=[
                {"state": r["state"], "id": r["id"], **json.loads(r["result"] or "{}")}
                for r in rows
            ],
        )


def queued():
    with db() as q:
        row = q(
            """SELECT i.batch FROM items i JOIN batches b ON b.id=i.batch
            WHERE (state='queued' OR (state='running' AND expires<=?)) AND b.config LIKE ?
            ORDER BY b.created LIMIT 1""",
            time.time(),
            '%"mode": "local"%',
        ).fetchone()
        return row["batch"] if row else None
