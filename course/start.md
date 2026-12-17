# 第一课　用证据解释 3 元差价

今天只需要 Python 的变量、列表、字典和函数。学过一次入门 Agent 课程后容易跳过的一步，是先把“完成任务”写成可以验证的条件。做完这节，你应能独自给出一个可复现的缺陷报告。

## 先不用浏览器

在根目录按 [README](../README.md) 安装依赖。把下列三行逐行放入 `uv run python` 打开的解释器，每行都先预测结果。最后输入 `exit()`。

```python
tickets = [3001, 3001]
subtotal = sum(tickets)
print(subtotal, subtotal * 85, len(tickets) * 200)
```

3001 表示分。两张合计 6002 分，乘 85 再除以 100 得 5101.7 分。四舍五入后加上 400 分，得到 5502 分。若先把服务费也打折会少收 60 分。请自己求出错误网页实际采用的折扣率，再去检查网页代码。

对照一张 10 分的练习票。八五折得到 8.5 分，业务要求取 9 分。Python 的 `round(8.5)` 取了几？正数分子加 50 再整除 100 为什么可行？把两张 10 分票分别取整与合计取整各算一次。这个反例会决定你的程序能不能过第一关。

## 读懂一轮观测

运行下面的命令，不需要启动服务。

```bash
uv run python -c "import json,pathlib; r=json.loads(pathlib.Path('evidence/discount.json').read_text(encoding='utf8')); print([(x['frame'],x['action']['op'],x['state']['quote']) for x in r['trace']])"
```

你会看到 search、member、pick、quote、finish。每行记的是**动作之前**的网页。quote 那行还没有金额，finish 那行才读到 5802。把 `state` 想成你按下暂停键时能看见的事实，`action` 是根据这些事实决定的下一步。模型和你的 Python 函数可以各自给建议，浏览器负责点击。

试着回答三个问题。预算 60 元时，两种报价都没超预算，为什么仍有缺陷？如果模型没有点试算就结束，应判网页出错还是任务未完成？如果一排剩 A2、A4，为什么“两张可售”仍不够？

## 让别人复现

运行 `uv run python -m booth.replay evidence/discount.json`。它会新建两个独立页面，按原动作重做，第二个只切换到稳定版。除报价外若观测或工具反馈发生分歧，回放会报 diverged 并指出第几帧。此时不可直接比较两个金额。

复制下面的格式到你的学习记录，先写自己的答案。

|字段|你要填写的内容|
|---|---|
|前置|版本、预算、身份、人数、可用座位|
|步骤|能让同学从初始页点出同样结果的最短步骤|
|期望|手算过程和适用条款|
|实际|金额、第一次异常出现的帧号|
|对照|同样的选择在稳定版得到什么|
|尚未验证|换身份、换人数、换排号会怎样|

打开控制台，改为普通用户、70 元预算再试。预测缺陷是否仍会触发。若你能解释两次差异，就去[编码实训](workshop.md)。如果列表和字典还生疏，先做下面的小练习。

## 补基础的小练习

```python
seats = [{"id": "A1", "available": True}, {"id": "A2", "available": False}]
for seat in seats:
    if seat["available"]:
        print(seat["id"])
```

新增 A3，让程序返回可售 ID 列表。再把 A1 改为已售。最后把循环移进函数，写 `assert available_ids(seats) == ["A3"]`。检查自己能否解释为何 print 的结果不能直接传给下一关。卡住时查 [Python 数据结构](https://docs.python.org/zh-cn/3/tutorial/datastructures.html) 和 [异常处理](https://docs.python.org/zh-cn/3/tutorial/errors.html)。
