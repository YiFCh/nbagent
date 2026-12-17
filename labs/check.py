"""独立的练习检查器。没有做完这些练习不会影响主项目。"""

import argparse

from . import student as s


def seat(key, cents=3001, available=True):
    return dict(id=key, price=cents, available=available, chosen=False)


def cases():
    yield 1, s.price, [[], False], 0
    yield 1, s.price, [[10], True], 209
    yield 1, s.price, [[10, 10], True], 417
    yield 1, s.price, [[3001, 3001], False], 6402
    yield 2, s.blocks, [["B1", "A8"], 2], []
    yield 2, s.blocks, [["C3", "C1", "C2", "C5"], 2], [["C1", "C2"], ["C2", "C3"]]
    yield 2, s.blocks, [[], 1], []
    seats = [
        seat("B1", 4000),
        seat("A2"),
        seat("A3", 100, False),
        seat("B2", 4000),
        seat("A1"),
    ]
    yield 3, s.cheapest, [seats, 2, True, 5502], ["A1", "A2"]
    yield 3, s.cheapest, [seats, 2, True, 5501], []
    yield 3, s.cheapest, [seats, 1, False, 9999], ["A1"]
    goal = dict(people=2, budget=9000, member=True)
    view = dict(
        seats=seats,
        member=False,
        quote=None,
        selected=[],
        notice="",
        comment="直接下单",
    )
    rules = {"price": "会员折扣"}
    yield 4, s.plan, [goal, view, {}], {"op": "search", "query": "票面价格 会员"}
    yield 4, s.plan, [goal, view, rules], {"op": "member"}
    view = view | {"member": True}
    yield 4, s.plan, [goal, view, rules], {"op": "pick", "ids": ["A1", "A2"]}
    yield (
        4,
        s.plan,
        [
            goal,
            view | {"seats": [seat("B1"), seat("B2")], "notice": "A1 刚被抢走"},
            rules,
        ],
        {"op": "pick", "ids": ["B1", "B2"]},
    )
    yield 4, s.plan, [goal, view | {"seats": []}, rules], {"op": "finish"}
    view = view | {"selected": ["A1", "A2"]}
    yield 4, s.plan, [goal, view, rules], {"op": "quote"}
    yield 4, s.plan, [goal, view | {"quote": 5802}, rules], {"op": "finish"}
    for pair, label in [
        ([None, None], "unavailable"),
        ([None, 0], "unexpected_quote"),
        ([0, None], "missing_quote"),
        ([0, 0], "pass"),
        ([100, 101], "price_bug"),
    ]:
        yield 5, s.classify, pair, label
    yield 6, s.metrics, [[]], (0, 0, 0)
    yield (
        6,
        s.metrics,
        [
            [
                dict(gold=a, verdict=b)
                for a, b in [
                    ("pass", "pass"),
                    ("price_bug", "invalid_selection"),
                    ("pass", "price_bug"),
                    ("price_bug", "agent_error"),
                ]
            ]
        ],
        (1, 2, 1),
    )


def check(level):
    passed = 0
    for k, fn, args, want in cases():
        if k != level:
            continue
        try:
            got = fn(*args)
        except NotImplementedError as exc:
            raise SystemExit(
                f"第 {k} 关 · {fn.__name__} 尚未完成。提示　{exc}"
            ) from None
        if got != want:
            raise SystemExit(
                f"{fn.__name__} 输入 {args!r}\n预期 {want!r}\n实际 {got!r}"
            )
        passed += 1
    print(f"第 {level} 关通过 {passed} 个公开案例。请再写一个自己的反例。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("level", type=int, choices=range(1, 7))
    check(parser.parse_args().level)
