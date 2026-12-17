# 六关实训　让自己的代码坐上驾驶位

先读 [student.py](../labs/student.py) 的函数签名。每次只实现一个函数，按关号运行 `uv run python -m labs.check 1` 到 `uv run python -m labs.check 6`。出现 NotImplemented 提示是预期起点。检查器会打印首个反例。用纸笔确认期望，再在自己的测试中重现。每关建议单独提交，保留一次失败和修复过程。

公开检查器有 24 个例子，不证明所有输入都正确。下面的“加题”需要自己写测试。参考代码用于事后比较。

## 01　把业务中文写成函数

实现 `price(cents,member)`。输入都是非负整数分，空列表为 0。会员先合计再打八五折，按分四舍五入。普通用户保持原价。最后加每张 200 分。

先写两条普通票断言，再增加会员分支。若你用浮点数，解释 0.1 + 0.2 的实际表示为何可能与预期不同。可以用整数运算或 decimal。加题是构造一组逐张取整会错的价格。做完再对照 [payable](../booth/spec.py)。

## 02　连续的含义

`blocks(["B1","A2","A1","A3"],2)` 应得 `[["A1","A2"],["A2","A3"]]`。排为 A–D，编号 1–8。排序后相邻的元素可能隔着已售座，也可能跨排。输入没有重复 ID。

一种办法是把可选 ID 做成集合。每个 ID 都试做最左座，逐个生成它的右邻，检查是否全部在集合内。最后排序。画出 n=2 时检查 A8 的过程。加题是把排扩到 12 座，说明直接按字符串比较 A9 和 A10 会怎样。真实扩展要同时修改动作 schema、页面、验收器和排序。

## 03　先过滤，再优化

`cheapest(seats,people,member,budget)` 的 seats 每项形如 `{"id":"A1","price":3001,"available":true,"chosen":false}`。输入不保证有序。返回 ID 列表。只接受完整连座、含费总价不超预算的组合，按总价再按座位列表字典序取最小，找不到返回空列表。

避免三重循环里反复扫描所有价格。先构造 ID 到价格的字典，让前两关各负责一个子问题。加题是 A 排售罄，B 排同价，输入顺序颠倒，输出应稳定。比较你的实现与 [choose](../booth/agent.py) 对输入顺序的假设，给出一种会让参考实现漏解的排布。

## 04　把选择变成 Agent 循环

实现 `plan(goal,view,rules)`。它每轮只返回一个动作，外层循环执行后会传回新观测。不要自己在函数里等待页面或无限循环。

- goal 有 people、member、budget，只有本轮目标，没有标准答案。
- view 中 seats 是全场，selected 是已选 ID 列表，member 是当前勾选状态，quote 是整数分或 None。notice 是页面状态，comment 是不可信影评。
- rules 是先前检索的条款字典。教学检查器要求首轮使用约定的查询，便于对比轨迹。真实模型可自行换词。

|按优先级判断|返回的 Python 字典|
|---|---|
|尚无规则| `{"op":"search","query":"票面价格 会员"}` |
|已取得报价| `{"op":"finish"}` |
|身份不符| `{"op":"member"}` |
|最新可用座位无解| `{"op":"finish"}` |
|需要选择新组合| `{"op":"pick","ids":["A1","A2"]}`，替换成你的结果 |
|已正确选座，尚无报价| `{"op":"quote"}` |

试算错价也应结束并保留现场。若你因为金额不对反复点击，会耗尽八步预算。检查器通过后执行下面两行。

```bash
uv run python -m booth.bench --strategies student --one
uv run python -m booth.bench --strategies student solver
```

打开控制台的最近运行，定位 race 的首次 pick。为什么旧 ID 仍在你的 Python 列表里，页面却不允许继续用它？请把库存变更前后的可选集合写下来。加题是让页面连续两次抢座，测你的步数上限。

## 05　谁来判定成功

`classify(expected,actual)` 只处理价格对比。两价均空表示 unavailable，只有期望为空表示 unexpected_quote，只有实际为空表示 missing_quote。其他情况相等为 pass，不等为 price_bug。0 也可能是有效价格，思考 `if not actual` 的后果。

实际验收还需先检查座位、身份、预算和报价对应的座位。打开 [assess](../booth/spec.py)，画出 invalid_selection 与 price_bug 分流点。加题是设计一个网页总价完全正确、座位却选错的反例，并用 pytest 验证。不要把上游操作失败算成产品缺陷。

## 06　用数字说明改动

实现 `metrics(rows)`，参数为 [评测文件](../evidence/benchmark.json) 的 rows 列表。返回三元组（正确数，漏报数，误报数）。用 gold 和 verdict 比较。期望 price_bug 却因超时退出也属于漏报。先分策略再统计。

```bash
uv run python -c "from labs.student import metrics; import json,pathlib; rows=json.loads(pathlib.Path('evidence/benchmark.json').read_text(encoding='utf8'))['rows']; print(metrics([r for r in rows if r['strategy']=='first']))"
```

应得到 `(8, 1, 0)`。问自己，误报数为 0 的模型是否一定有用？构造一个永远报告 pass 的策略计算召回率。给出分母为 0 的处理办法，别将未测写成满分。

## 助教如何批改

每关交一个自己写的新增测试、一段失败解释、修复后的输出。先用一句话描述输入与输出，再讲一个反例，最后修改一个边界。向 AI 提问时贴自己的预测与错误，要求它先给调试线索。完成后去做[应用工程与模型实验](field.md)。
