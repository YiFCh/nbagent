import json
from pathlib import Path

from booth.browser import chromium
from booth.replay import replay


def test_counterfactual():
    record = json.loads(Path("evidence/discount.json").read_text(encoding="utf8"))
    with chromium() as browser:
        candidate = replay(browser, record)
        baseline = replay(browser, record, True)
        assert candidate["verdict"] == "price_bug"
        assert baseline["verdict"] == "pass"
        assert candidate["actual"] - baseline["actual"] == 300
        record["trace"][0]["state"]["member"] = True
        assert replay(browser, record) == dict(
            verdict="diverged", frame=0, changed=["member"]
        )
