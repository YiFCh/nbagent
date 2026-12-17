import json
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pydantic import ValidationError

from practice.grade import grade
from scout import agents, api, memory, store
from scout.core import Brief, Claim, Findings, retrieve, verify
from solutions import steps


@pytest.fixture
def brief(monkeypatch, tmp_path):
    for name in ("SCOUT_PG", "SCOUT_REDIS", "NB_KEY", "NB_EMBED"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SCOUT_DB", str(tmp_path / "test.sqlite"))
    store.init()
    return Brief.model_validate_json(Path("samples/brief.json").read_bytes())


@pytest.mark.parametrize("n", range(1, 11))
def test_course(n):
    assert grade(steps, n) > 0


def test_input(brief):
    with pytest.raises(ValidationError):
        Brief.model_validate(brief.model_dump() | {"jobs": [brief.jobs[0]] * 2})
    with pytest.raises(ValueError):
        store.submit(brief.model_copy(update={"cities": ["X"]}))


def test_checkpoint(brief):
    key = store.submit(brief)
    store.work(key, 2)
    assert sum(x["state"] == "done" for x in store.status(key)["items"]) == 2
    assert store.submit(brief) == key
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(store.work, [key] * 4))
    result = store.status(key)
    assert len(result["items"]) == 30 and all(
        r["attempt"] == 1 for r in result["items"]
    )
    assert result["items"][7]["flags"]
    assert store.submit(brief.model_copy(update={"resume": "另一个人"})) != key


def test_lease(brief, monkeypatch):
    key = store.submit(brief)
    old = store.claim(key)
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 301)
    new = store.claim(key)
    assert old[0] == new[0] and old[2] != new[2]
    assert not store.commit(key, old[0].id, old[2], {})
    assert store.commit(key, new[0].id, new[2], {"error": "Timeout"})
    assert store.retry(key) == 1


def test_evidence(brief):
    job = brief.jobs[0]
    result = verify(
        job,
        brief.resume,
        Findings(
            claims=[
                Claim(skill="Python", kind="必需", source="伪造"),
                Claim(
                    skill="SQL",
                    source=job.text.splitlines()[0],
                    kind="必需",
                    proof="虚构 SQL 经历",
                ),
            ]
        ),
    )
    assert result["gaps"] == ["SQL"] and len(result["flags"]) == 2


def test_model_and_critic(brief, monkeypatch):
    monkeypatch.setenv("NB_MODEL", "mock")
    job = brief.jobs[0]
    proof = brief.resume.splitlines()[1]
    actions = iter(
        [
            ("search", {"query": "Python"}),
            (
                "submit",
                {
                    "claims": [
                        {
                            "skill": "Python",
                            "kind": "必需",
                            "source": job.text.splitlines()[0],
                            "proof": proof,
                        }
                    ]
                },
            ),
            ("review", {"decision": "check", "reason": "漏提 SQL"}),
        ]
    )

    def post(path, body):
        name, obj = next(actions)
        if name == "submit":
            assert proof in body["messages"][1]["content"]
        assert name in [x["function"]["name"] for x in body["tools"]]
        return {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {"function": {"name": name, "arguments": json.dumps(obj)}}
                        ]
                    }
                }
            ]
        }

    monkeypatch.setattr(agents, "post", post)
    result = agents.investigate(job, brief.resume, "team")
    assert result["matched"] == 1 and result["flags"] == ["模型复核 · 漏提 SQL"]
    assert len(result["trace"]) == 3


def test_invalid_tool(brief, monkeypatch):
    monkeypatch.setenv("NB_MODEL", "mock")
    monkeypatch.setattr(
        agents,
        "post",
        lambda *a: {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {"function": {"name": "send", "arguments": "{}"}}
                        ]
                    }
                }
            ]
        },
    )
    result = agents.investigate(brief.jobs[0], brief.resume, "model")
    assert "error" in result and len(result["trace"]) == 1


def test_dense():
    docs = ["开发服务", "写 SQL"]
    assert retrieve(docs, "接口", lambda _: [[1, 0], [1, 0], [0, 1]]) == [docs[0]]
    with pytest.raises(ValueError):
        retrieve(docs, "接口", lambda _: [[1, 0]])


def test_memory(brief, monkeypatch):
    memory.remember("a", "独立使用 FastAPI", 1)
    assert memory.recall("a") and not memory.recall("b")
    with monkeypatch.context() as m:
        now = time.time()
        m.setattr(time, "time", lambda: now + 86401)
        assert memory.recall("a") == []
    memory.forget("a")
    assert not memory.recall("a")


def test_api(brief):
    brief.jobs = brief.jobs[:1]
    brief.jobs[0].title = "=1+2"
    with TestClient(api.app) as c:
        key = c.post("/batches", json=brief.model_dump()).json()["id"]
        path = f"/batches/{key}/jobs.xlsx"
        assert c.get(path).status_code == 409
        assert store.queued() == key
        store.work(key)
        assert store.queued() is None
        x = load_workbook(BytesIO(c.get(path).content))
        assert x.worksheets[0]["B2"].data_type == "s"
        assert x.worksheets[0]["B2"].value == "=1+2"
        assert c.get("/batches/missing").status_code == 404


def test_student(brief, monkeypatch):
    import practice.mine

    monkeypatch.setattr(practice.mine, "decide", steps.decide)
    assert agents.investigate(brief.jobs[0], brief.resume, "student")["matched"] == 2
