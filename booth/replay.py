"""Re-run recorded tools in a clean browser, without querying a model."""

import argparse
import json
from pathlib import Path

from .agent import Action
from .browser import act, chromium, cinema, observe
from .spec import Task, assess, search


def replay(browser, report, stable=False):
    task = Task.model_validate(report["task"])
    if stable:
        task = task.model_copy(update={"build": "stable"})
    with cinema(browser, task) as page:
        for i, row in enumerate(report["trace"]):
            state = observe(page)
            # Counterfactual replay permits a different price, but no other page changes.
            changed = [
                k
                for k in state
                if state[k] != row["state"].get(k) and not (stable and k == "quote")
            ]
            if changed or "error" in row or row.get("effect") == "stale":
                return {"verdict": "diverged", "frame": i, "changed": changed}
            action = Action.model_validate(row["action"])
            if action.op == "finish":
                return assess(task, state)
            effect = (
                search(action.query)
                if action.op == "search"
                else act(page, action, state, task)
            )
            if effect != row.get("effect"):
                return {"verdict": "diverged", "frame": i, "changed": ["effect"]}
    return {"verdict": "incomplete"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    record = json.loads(args.report.read_text(encoding="utf8"))
    with chromium() as browser:
        original = replay(browser, record)
        stable = replay(browser, record, True)
    print(json.dumps({"recorded_build": original, "stable": stable}, indent=2))
    if original["verdict"] != record["verdict"] or stable["verdict"] not in {
        "pass",
        "unavailable",
    }:
        raise SystemExit(1)
