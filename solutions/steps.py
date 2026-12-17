"""对照解法。只实现小练习的输入契约，大项目需要额外校验。"""

import re


def clauses(text):
    return [s.strip() for s in re.split("[，；\n]", text) if s.strip()]


def decide(text):
    return {
        skill
        for line in clauses(text)
        if not re.search("加分|无需|优先", line)
        for skill in ("Python", "SQL")
        if skill.lower() in line.lower()
    }


def loop(planner, lookup, limit):
    history = []
    seen = set()
    for _ in range(limit):
        op, key = planner(history)
        if op == "finish":
            return "done"
        if op != "read":
            return "unknown"
        if key in seen:
            return "repeat"
        seen.add(key)
        history.append((key, lookup(key)))
    return "budget"


def recall(rankings, targets, k):
    return sum(t in ranking[:k] for ranking, t in zip(rankings, targets)), len(targets)


def remember(history, new, n):
    if n <= 0:
        return []
    return [row for row in [*history, new] if row.get("confirmed") is True][-n:]


def project(point, image, canvas):
    if min(*image, *canvas) <= 0 or any(
        not 0 <= x < upper for x, upper in zip(point, image)
    ):
        raise ValueError
    return tuple(p * w // s for p, s, w in zip(point, image, canvas))


def route(allowed, name, args):
    if (
        name != "evidence"
        or name not in allowed
        or set(args) != {"job_id", "query"}
        or not all(isinstance(v, str) and v.strip() for v in args.values())
    ):
        raise ValueError
    return allowed[name](**args)


def cite(line, docs):
    return sorted(k for k, v in docs.items() if line.strip() and line in v.splitlines())


def reconcile(research, review):
    return research & review, research ^ review


def can_commit(state, current, received):
    return state == "running" and bool(current) and current == received
