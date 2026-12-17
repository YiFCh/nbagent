"""每次只写一个函数。运行 uv run python -m practice.grade 1 到 10。"""


def clauses(text):
    """按中文逗号、分号、换行拆分并清理空白，保留顺序、去掉空串。"""
    raise NotImplementedError("先把三种分隔符统一为换行")


def decide(text):
    """只识别 Python/SQL 两种必需技能，返回集合。按子句排除 加分、无需、优先。"""
    raise NotImplementedError("先用 clauses，再判断每个子句")


def loop(planner, lookup, limit):
    """planner(history) 返回 ('read',key) 或 ('finish',None)，返回终止原因字符串。"""
    raise NotImplementedError("历史为 (key,结果) 列表，调用前检查预算与重复")


def recall(rankings, targets, k):
    """每个查询一个标准 ID。返回 (前 k 命中次数,查询数)，空输入也要支持。"""
    raise NotImplementedError("先用 zip 配对，再检查切片")


def remember(history, new, n):
    """合并并截断到最近 n 条可信事实，输入是带 confirmed 字段的字典列表，不能修改原列表。"""
    raise NotImplementedError("只保留 confirmed 严格为 True 的记录，注意 -0")


def project(point, image, canvas):
    """截图像素坐标映射为控件坐标。二元组均为整数，尺寸非正或越界应报 ValueError。"""
    raise NotImplementedError("横纵分别缩放，使用整除")


def route(allowed, name, args):
    """仅允许 evidence，参数只能是非空字符串 job_id 和 query，非法调用抛 ValueError。"""
    raise NotImplementedError("比较参数名集合，然后调用 allowed[name](**args)")


def cite(line, docs):
    """返回完全包含该独立原文行的文档 ID 列表，按 ID 排序，空行无效。"""
    raise NotImplementedError("不能用字符串子串代替行匹配")


def reconcile(research, review):
    """两个技能集合返回 (共同项,争议项)，结果均为集合。"""
    raise NotImplementedError("思考交集和对称差")


def can_commit(state, current, received):
    """仅 running 且当前有非空租约，令牌一致才可提交。返回 bool。"""
    raise NotImplementedError("两个 None 相等不代表有权限")
