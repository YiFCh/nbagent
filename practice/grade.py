import argparse

from . import mine


def cases(s):
    yield 1, s.clauses, ("要求 SQL， Python 加分；\n",), ["要求 SQL", "Python 加分"]
    yield 1, s.clauses, ("；  ",), []
    yield 2, s.decide, ("熟悉 Python，无需 SQL",), {"Python"}
    yield 2, s.decide, ("SQL 优先；Python 加分",), set()
    yield 2, s.decide, ("掌握 python 和 sql",), {"Python", "SQL"}
    yield (
        3,
        s.loop,
        (
            lambda h: ("finish", None) if h == [("a", 1)] else ("read", "a"),
            {"a": 1}.get,
            2,
        ),
        "done",
    )
    yield 3, s.loop, (lambda h: ("read", "a"), str, 2), "repeat"
    yield 3, s.loop, (lambda h: ("buy", "a"), str, 2), "unknown"
    yield 3, s.loop, (lambda h: ("read", "a"), str, 1), "budget"
    yield 4, s.recall, ([["a", "b"], []], ["b", "b"], 1), (0, 2)
    yield 4, s.recall, ([["a", "b"], []], ["b", "b"], 2), (1, 2)
    yield 4, s.recall, ([], [], 1), (0, 0)
    x = {"confirmed": True, "id": 1}
    y = {"confirmed": True, "id": 2}
    yield 5, s.remember, ([x], y, 1), [y]
    yield 5, s.remember, ([x], {"confirmed": "true"}, 2), [x]
    yield 5, s.remember, ([x], y, 0), []
    yield 6, s.project, ((99, 49), (100, 50), (50, 100)), (49, 98)
    yield 6, s.project, ((100, 0), (100, 100), (50, 50)), ValueError
    yield 6, s.project, ((1, 1), (2, 2), (0, 1)), ValueError
    tools = {"evidence": lambda job_id, query: job_id + query}
    args = {"job_id": "J01", "query": "SQL"}
    yield 7, s.route, (tools, "evidence", args), "J01SQL"
    yield 7, s.route, (tools, "evidence", args | {"path": "x"}), ValueError
    yield 7, s.route, (tools, "other", args), ValueError
    yield 7, s.route, (tools, "evidence", args | {"query": " "}), ValueError
    docs = {"J2": "熟悉 SQL", "J1": "Git\n熟悉 SQL"}
    yield 8, s.cite, ("熟悉 SQL", docs), ["J1", "J2"]
    yield 8, s.cite, ("SQL", docs), []
    yield 9, s.reconcile, ({"A", "B"}, {"B", "C"}), ({"B"}, {"A", "C"})
    yield 9, s.reconcile, (set(), set()), (set(), set())
    for state, a, b, want in [
        ("done", "x", "x", False),
        ("running", None, None, False),
        ("running", "a", "b", False),
        ("running", "a", "a", True),
    ]:
        yield 10, s.can_commit, (state, a, b), want


def grade(module, level):
    count = 0
    for n, fn, args, want in cases(module):
        if n != level:
            continue
        before = repr(args)
        try:
            got = fn(*args)
        except ValueError:
            got = ValueError
        if repr(args) != before:
            raise AssertionError("输入被修改")
        if got != want:
            raise AssertionError(f"{fn.__name__} {args} 预期 {want!r}，得到 {got!r}")
        count += 1
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("n", type=int, choices=range(1, 11))
    n = parser.parse_args().n
    try:
        print("通过公开样例", grade(mine, n))
    except (NotImplementedError, AssertionError) as exc:
        raise SystemExit(str(exc)) from None
