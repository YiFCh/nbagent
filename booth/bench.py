import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from uuid import uuid4

from .agent import run
from .browser import chromium
from .spec import Task


def benchmark(cases, strategies, root, headed=False):
    rows = []
    with chromium(headed) as browser:
        for name, n, member, budget, layout, build, gold in cases:
            task = Task(
                people=n, member=member, budget=budget, layout=layout, build=build
            )
            for strategy in strategies:
                key = uuid4().hex
                r = run(browser, task, root / key, strategy)
                rows.append(
                    dict(
                        case=name,
                        id=key,
                        strategy=strategy,
                        gold=gold,
                        ok=r["verdict"] == gold,
                        **{
                            k: r[k]
                            for k in (
                                "verdict",
                                "steps",
                                "ms",
                                "tokens",
                                "calls",
                                "model",
                            )
                        },
                    )
                )
    summary = {}
    for s in strategies:
        group = [r for r in rows if r["strategy"] == s]
        summary[s] = dict(
            n=len(group),
            correct=sum(r["ok"] for r in group),
            bugs=sum(r["gold"] == "price_bug" for r in group),
            missed=sum(r["gold"] == "price_bug" and not r["ok"] for r in group),
            false_alarm=sum(r["verdict"] == "price_bug" and not r["ok"] for r in group),
            calls=sum(r["calls"] for r in group),
            median_ms=median(r["ms"] for r in group),
        )
    return dict(summary=summary, rows=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cases", type=Path, default=Path(__file__).with_name("cases.json"))
    p.add_argument(
        "--strategies",
        nargs="+",
        choices=["solver", "first", "model", "vision", "student"],
        default=["first", "solver"],
    )
    p.add_argument("--live", action="store_true")
    p.add_argument("--headed", action="store_true")
    p.add_argument("--one", action="store_true")
    a = p.parse_args()
    if set(a.strategies) & {"model", "vision"} and not a.live:
        p.error("use --live to allow billable requests")
    cases = json.loads(a.cases.read_text(encoding="utf8"))
    if a.one:
        cases = cases[:1]
    result = benchmark(cases, a.strategies, Path(".runs"), a.headed)
    result["cases_sha256"] = hashlib.sha256(
        json.dumps(cases, ensure_ascii=False).encode()
    ).hexdigest()
    Path(".runs/bench.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(json.dumps(result["summary"], indent=2))
    if any(not r["ok"] and r["strategy"] != "first" for r in result["rows"]):
        raise SystemExit(1)
