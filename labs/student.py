"""你的代码写这里。每完成一关，运行 uv run python -m labs.check 关号。"""


def price(cents: list[int], member: bool) -> int:
    """01 票面价列表 → 含服务费的应付分。空列表返回 0。"""
    raise NotImplementedError("先画出票面、折扣、服务费三列")


def blocks(available: list[str], n: int) -> list[list[str]]:
    """02 枚举所有同排连续的 n 个座位。输入无重复，可能乱序。按字典序返回。"""
    raise NotImplementedError("试试固定起点，再检查右边 n-1 个编号")


def cheapest(seats: list[dict], people: int, member: bool, budget: int) -> list[str]:
    """03 选择预算内总价最低的连座。平局取字典序最小的，找不到返回 []。"""
    raise NotImplementedError("先过滤已售，再复用前两关")


def plan(goal: dict, view: dict, rules: dict) -> dict:
    """04 每轮只给一个动作。字段和例子见 course/workshop.md。"""
    raise NotImplementedError("先处理终止条件，再做状态转移")


def classify(expected: int | None, actual: int | None) -> str:
    """05 两价均空为 unavailable，只有期望为空为 unexpected_quote，
    只有实价为空为 missing_quote，两者相等为 pass，否则 price_bug。
    """
    raise NotImplementedError("零元也是一个报价")


def metrics(rows: list[dict]) -> tuple[int, int, int]:
    """06 从 bench.json 的 rows 返回 (正确数, 漏报数, 误报数)。"""
    raise NotImplementedError("对比 gold 和 verdict，不能信任预计算的 ok")
