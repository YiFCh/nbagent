import json
from collections import Counter
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PRACTICE = {
    "Agent": "手写有最大步数的工具循环，测试伪造工具名",
    "RAG": "给检索器增加十条同义改写，比较 Hit@4",
    "SQL": "按批次聚合失败率，验证重复提交不会重复计数",
    "Python": "独立写抽取函数，用否定句验证边界",
    "MCP": "为 MCP 增加按 ID 查证据，并测试不存在的 ID",
    "Docker": "构建镜像、重启 worker、核对批次状态",
    "Redis": "停掉 Redis，测试轮询能否继续领取任务",
    "向量检索": "比较余弦召回与词法召回，记录新出现的误报",
    "评测": "冻结十份未见岗位并统计抽取的精确率与召回率",
    "Playwright": "完成映检的抢座恢复与跨版本回放",
    "并发": "用两个 worker 竞争同一任务，证明旧结果不能覆盖新结果",
    "FastAPI": "新增按技能查岗位接口并测试 404 与 422",
    "多模态": "用同一影院任务对比截图与 DOM 决策",
    "Linux": "查找运行进程，分析一次端口冲突和恢复过程",
    "Git": "用独立分支完成一个红灯测试和修复提交",
}


def summary(batch):
    ready = [r for r in batch["items"] if r["state"] == "done"]
    ranked = sorted(
        ready,
        key=lambda r: (bool(r["flags"]), -r["matched"] / max(r["total"], 1), r["id"]),
    )
    gaps = Counter(skill for row in ready if not row["flags"] for skill in row["gaps"])
    return ranked, gaps.most_common()


def export(batch):
    if any(r["state"] != "done" for r in batch["items"]):
        raise ValueError("incomplete batch")
    rows, gaps = summary(batch)
    book = Workbook()
    book.remove(book.active)

    def sheet(title, headers, widths):
        ws = book.create_sheet(title)
        ws.append(headers)
        ws.freeze_panes = "B2"
        for col, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(col)].width = width
        for c in ws[1]:
            c.fill = PatternFill("solid", fgColor="174B49")
            c.font = Font(color="FFFFFF", bold=True)
        return ws

    def add(ws, values):
        ws.append(values)
        for cell in ws[ws.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[ws.max_row].height = 45

    overview = sheet(
        "岗位对照",
        ["编号", "岗位", "城市", "有证据", "必需项", "待补证据", "人工复核"],
        [12, 27, 12, 10, 10, 35, 48],
    )
    sources = sheet(
        "原文依据",
        ["编号", "技能", "类别", "岗位原文", "简历原文"],
        [12, 18, 12, 55, 55],
    )
    plan = sheet(
        "练习计划", ["优先序", "技能", "涉及岗位", "练习与交付"], [12, 18, 14, 60]
    )
    for r in rows:
        add(
            overview,
            [
                r["id"],
                r["title"],
                r["city"],
                r["matched"],
                r["total"],
                "、".join(r["gaps"]),
                "；".join(r["flags"]),
            ],
        )
        for c in r["claims"]:
            add(
                sources,
                [
                    r["id"],
                    c["skill"],
                    c["kind"],
                    c["source"],
                    c["proof"] or "未找到证据",
                ],
            )
    for i, (skill, count) in enumerate(gaps, 1):
        add(plan, [i, skill, count, PRACTICE[skill]])
    for ws in book:
        ws.auto_filter.ref = ws.dimensions
    stream = BytesIO()
    book.save(stream)
    checked = load_workbook(BytesIO(stream.getvalue()))
    if checked.worksheets[0].max_row != len(rows) + 1 or any(
        c.data_type == "f" for ws in checked for line in ws for c in line
    ):
        raise ValueError("workbook verification failed")
    return stream.getvalue()


def save(batch, folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(
        json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf8"
    )
    if not all(r["state"] == "done" for r in batch["items"]):
        return False
    (folder / "jobs.xlsx").write_bytes(export(batch))
    rows, gaps = summary(batch)
    lines = [
        "# 本轮学习计划",
        "",
        f"已分析 {len(rows)} 个岗位，{sum(bool(r['flags']) for r in rows)} 个需复核，未计入下列频次。缺少文字证据不等于不会。",
        "",
    ]
    for i, (skill, count) in enumerate(gaps[:5], 1):
        ids = "、".join(r["id"] for r in rows if not r["flags"] and skill in r["gaps"])
        lines.append(f"{i}. **{skill}**　{count} 个岗位（{ids}）。{PRACTICE[skill]}。")
    (folder / "plan.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    return True
