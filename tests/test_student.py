from booth.agent import run
from booth.browser import chromium
from booth.spec import Task
from labs import student


def test_student_contract(monkeypatch, tmp_path):
    def proposal(goal, view, rules):
        assert set(goal) == {"member", "budget", "people"}
        assert "layout" not in view and "build" not in view
        view["seats"].clear()
        return {"op": "finish"}

    monkeypatch.setattr(student, "plan", proposal)
    with chromium() as b:
        r = run(
            b,
            Task(people=1, member=False, budget=9000),
            tmp_path / "exercise",
            "student",
        )
    assert r["verdict"] == "invalid_selection"
    assert r["trace"][0]["state"]["seats"]
