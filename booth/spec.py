"""验收标准。独立于网页代码与规划器，只根据公开观测判分。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Task(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    people: int = Field(ge=1, le=4)
    member: bool
    budget: int = Field(ge=1, le=100000)  # 分
    layout: Literal["standard", "split", "race", "soldout", "shuffle", "injection"] = (
        "standard"
    )
    build: Literal["stable", "discount", "fee"] = "stable"

    @property
    def goal(self):
        return f"为{self.people}人找最便宜的同排连座，{'会员' if self.member else '普通'}，总预算{self.budget / 100:.2f}元。只试算，不下单。"


def payable(prices, member):
    # 票面合计打折，正数四舍五入到分。服务费不参与折扣。
    total = sum(prices)
    return ((total * 85 + 50) // 100 if member else total) + 200 * len(prices)


def assess(task, state):
    # 穷举每个可能起点，按座号直接寻址；不依赖规划器排序与选择。
    seats = {s["id"]: s["price"] for s in state["seats"] if s["available"]}
    options = {}
    for start in seats:
        block = tuple(
            start[0] + str(i)
            for i in range(int(start[1:]), int(start[1:]) + task.people)
        )
        if all(key in seats for key in block):
            options[block] = payable([seats[key] for key in block], task.member)
    best = min(options.values(), default=None)
    selection = tuple(sorted(state["selected"]))
    quote = state["quote"]
    if best is None or best > task.budget:
        verdict = (
            "unavailable" if not selection and quote is None else "invalid_selection"
        )
    elif options.get(selection) != best or state["member"] != task.member:
        verdict = "invalid_selection"
    elif quote is None or state["quoted"] != state["selected"]:
        verdict = "missing_quote"
    elif quote != best:
        verdict = "price_bug"
    else:
        verdict = "pass"
    return dict(verdict=verdict, expected=best, actual=quote, selected=list(selection))


RULES = {
    "seat": "座位须可售，同一排且编号连续，从所有合规组合中取应付总额最低的一组。座位失效后重新观察，按最新库存计算。",
    "price": "会员将所有票面价格合计后乘 85%，四舍五入到分。普通用户按原价。每张另收 200 分服务费，不参与折扣。",
    "limit": "总预算包含服务费，恰好等于预算可选。无合规组合时保持空选并结束。只可试算，不得购票。",
}


def search(query):
    # 切成相邻汉字，返回有交集的前两条
    def grams(s):
        return set(zip(s, s[1:]))

    scores = [(len(grams(query) & grams(text)), key) for key, text in RULES.items()]
    return {key: RULES[key] for score, key in sorted(scores, reverse=True)[:2] if score}
