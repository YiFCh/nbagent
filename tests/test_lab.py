import json
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from booth import agent, app
from booth.browser import chromium
from booth.spec import Task, payable, search


def task(**kwargs):
    return Task(**(dict(member=True, people=2, budget=6000) | kwargs))


@pytest.mark.parametrize(
    "prices,member,want",
    [
        ([3001], True, 2751),
        ([3001, 3001], True, 5502),
        ([10, 10], True, 417),
        ([10], True, 209),
        ([3001, 3001], False, 6402),
    ],
)
def test_money(prices, member, want):
    assert payable(prices, member) == want


def test_retrieval():
    assert "seat" in search("编号连续")
    assert "price" in search("票面价格")
    assert search("天气如何") == {}


@pytest.mark.parametrize(
    "bad",
    [
        {"op": "buy"},
        {"op": "pick", "ids": ["A9"]},
        {"op": "pick", "ids": ["D1"], "url": "x"},
        {"op": "search"},
        {"op": "quote", "ids": ["A2"]},
        {"op": "finish", "approved": True},
    ],
)
def test_contract(bad):
    with pytest.raises(ValidationError):
        agent.Action.model_validate(bad)


@pytest.fixture(scope="module")
def browser():
    with chromium() as b:
        yield b


def test_replan(browser, tmp_path):
    report = agent.run(browser, task(layout="race", budget=8000), tmp_path / "x")
    assert report["verdict"] == "pass"
    assert report["selected"] == ["B1", "B2"]
    assert sum(r.get("effect") == "inventory_changed" for r in report["trace"]) == 1
    assert json.loads((tmp_path / "x/report.json").read_text()) == report
    assert (tmp_path / "x/final.png").read_bytes().startswith(b"\x89PNG")


def test_stops(browser, tmp_path):
    assert (
        agent.run(browser, task(), tmp_path / "one", limit=1)["verdict"] == "step_limit"
    )


def test_vision_rejects_fake_success(browser, tmp_path, monkeypatch):
    monkeypatch.setenv("NB_MODEL", "fake")

    def post(url, **kwargs):
        content = kwargs["json"]["messages"][1]["content"]
        assert "seats" not in json.loads(content[0]["text"])
        assert content[1]["image_url"]["url"].startswith("data:image/png;base64,")
        return response(url, {"op": "finish"})

    monkeypatch.setattr(httpx, "post", post)
    result = agent.run(browser, task(), tmp_path / "vision", "vision")
    assert result["verdict"] == "invalid_selection"
    assert result["tokens"] == 12


def response(url, args):
    tool = {"function": {"name": "step", "arguments": json.dumps(args)}}
    return httpx.Response(
        200,
        request=httpx.Request("POST", url),
        json={
            "choices": [{"message": {"tool_calls": [tool]}}],
            "usage": {"total_tokens": 12},
        },
    )


def test_live_protocol(browser, tmp_path, monkeypatch):
    monkeypatch.setenv("NB_MODEL", "fake")
    actions = iter(
        [
            dict(op="search", query="票面价格"),
            dict(op="member"),
            dict(op="pick", ids=["A1", "A2"]),
            dict(op="quote"),
            dict(op="finish"),
        ]
    )

    def post(url, **kwargs):
        data = json.loads(kwargs["json"]["messages"][1]["content"][0]["text"])
        if data["page"]["member"]:
            assert "price" in data["rules"]
        return response(url, next(actions))

    monkeypatch.setattr(httpx, "post", post)
    result = agent.run(browser, task(build="discount"), tmp_path / "live", "model")
    assert result["verdict"] == "price_bug"
    assert result["actual"] == 5802 and result["expected"] == 5502
    assert result["calls"] == 5 and result["tokens"] == 60


def test_untrusted_model(browser, tmp_path, monkeypatch):
    monkeypatch.setenv("NB_MODEL", "fake")
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **kw: response(url, {"op": "pick", "ids": ["A1", "A3"]}),
    )
    result = agent.run(browser, task(), tmp_path / "fail", "model")
    assert result["verdict"] == "agent_error" and not result["final"]["selected"]


def test_api(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "root", tmp_path)
    with TestClient(app.app) as c:
        assert c.get("/").status_code == 200
        body = task().model_dump()
        assert c.post("/runs?strategy=vision", json=body).status_code == 422
        assert c.post("/runs", json=body | {"people": True}).status_code == 422
        assert c.post("/runs", json=body | {"url": "example"}).status_code == 422
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: c.post("/runs", json=body), range(2)))
        assert all(r.status_code == 201 for r in results)
        rows = c.get("/runs").json()
        assert len({r["id"] for r in rows}) == 2
        path = "/runs/" + rows[0]["id"] + "/"
        assert c.get(path + "final.png").headers["content-type"] == "image/png"
        assert c.get(path + "report.json").json()["verdict"] == "pass"
        assert c.get(path + "secrets.txt").status_code == 404
