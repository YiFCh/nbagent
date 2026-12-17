"""Measure requirement extraction separately from resume evidence."""

import json
from pathlib import Path

from .core import Job, extract, verify


def evaluate(data, naive):
    tp = fp = fn = 0
    errors = []
    for text, expected in data:
        j = Job(id="demo", city="北京", title="研发", text=text)
        facts = extract(j, "", naive)
        got = (
            {c.skill for c in facts.claims if c.kind == "必需"}
            if naive
            else {
                c["skill"]
                for c in verify(j, "", facts)["claims"]
                if c["kind"] == "必需"
            }
        )
        gold = set(expected)
        tp += len(got & gold)
        fp += len(got - gold)
        fn += len(gold - got)
        if got != gold:
            errors.append(dict(text=text, expected=expected, got=sorted(got)))
    return dict(tp=tp, fp=fp, fn=fn, errors=errors)


if __name__ == "__main__":
    data = json.loads(Path("samples/eval.json").read_text(encoding="utf8"))
    print(
        json.dumps(
            {
                name: evaluate(data, naive)
                for name, naive in [("keywords", True), ("local", False)]
            },
            ensure_ascii=False,
            indent=2,
        )
    )
