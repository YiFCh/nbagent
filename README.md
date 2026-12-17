# 映检　｜　让 Agent 找到一张电影票里的错误

**Python · Playwright · FastAPI · Tool Calling · 视觉模型 · 自动评测**

会员买两张 30.01 元的票，每张另收 2 元服务费。网页报了 58.02 元。模型说它已经成功选座。你怎么判断出错的是模型、网页，还是测试本身？

这是一门中文项目课。你会写一个能操作真实 Chromium 的测试 Agent，让它在模拟影院中选座、遇到抢座后重新规划、读取报价、留存证据，再把相同动作放到稳定版本复测。所有场景均为合成数据，没有真实购票入口。

[今天的第一课](course/start.md)　·　[六关编码实训](course/workshop.md)　·　[模型与浏览器实验](course/field.md)　·　[毕业考核与面试](course/final.md)　·　[实测记录](evidence/benchmark.json)

![候选版试算 58.02 元，独立核验为 55.02 元。控制台可回放每轮观测和动作。](evidence/console.png)

## 先做一次取证

在仓库根目录运行。建议 Python 3.12，使用 [uv](https://docs.astral.sh/uv/getting-started/installation/) 管理依赖。首次安装需联网，此后的离线实验无需模型账号。

```bash
uv sync --locked --python 3.12
uv run --frozen playwright install chromium
uv run --frozen python -m booth.replay evidence/discount.json
uv run --frozen uvicorn booth.app:app --host 127.0.0.1 --port 3000
```

已有系统 Chromium 的 Linux 云机可跳过第二行，先运行 `export CHROME=/usr/bin/chromium`。若浏览器缺系统库，可在具备相应安装权限的机器使用 `uv run playwright install --with-deps chromium`。本机访问 [实验室](http://127.0.0.1:3000) 或 [接口文档](http://127.0.0.1:3000/docs)。云端使用平台的私有端口转发。终端 Ctrl+C 关闭服务。

回放应先得到 `price_bug`，再得到 `pass`。网页点「运行测试」，从最后一帧倒着查。选座时点了什么？何时第一次看到了错误？切换到稳定版再跑一次。具体操作见[第一课](course/start.md)。

## 学习路径

适合已接触过单 Agent 工具调用、还没有独立交付过应用的学习者。允许查文档。每一阶段都留一份自己写的代码和失败记录。

|阶段|动手产物|进入下一阶段的标准|
|---|---|---|
|入门诊断|一份能复现的缺陷报告|能独立手算票价并指出出错步骤|
|01–03 Python|金额、连座、预算求解器|通过公开测试，能应对乱序、跨排和一分钱边界|
|04–06 Agent|接入浏览器的个人策略、判定器、评测统计|自己的代码能处理抢座，能解释漏报|
|工程实验|浏览器适配器、受限工具、HTTP 服务、故障回放|能复现一次页面变更引发的故障并修复|
|模型实验|文本与截图规划、规则检索、成本与错误对照|能拿出真实调用证据，分清模型能力和程序保证|
|独立毕业项目|新规则、陌生布局、接口变更、盲测与答辩|别人能复跑，临时改需求也能交付|

练习只改 [labs/student.py](labs/student.py)，文件有意留空，先运行 `uv run python -m labs.check 1` 看提示。参考系统和练习相互独立。第四关完成后可让自己的策略在相同的真实浏览器下参赛。

```bash
uv run --frozen python -m booth.bench --strategies student --one
uv run --frozen python -m booth.bench
uv run --frozen pytest -q
```

## 哪些结论已经有证据

|策略|输入|正确判定|漏报的价格缺陷|
|---|---|---|---|
|first|按展示顺序尝试首组预算内空位|8 / 14|1 / 2|
|solver|按排检查连续性并比较总价|14 / 14|0 / 2|
|model|结构化页面观测 + 函数调用|需自行接入实测|待测|
|vision|截图 + 部分结构化状态 + 函数调用|需自行接入实测|待测|

另用 [106 号种子生成的 18 道题](evidence/exam-106.json) 测试 solver，18 道判定正确，其中 6 道应报告错价。生成方式见[毕业考核](course/final.md)。两份报告都去掉了仅当前机器有效的截图目录 ID。

上表来自仓库内已知的 14 道开发题，包含人为植入的两条应报错样例。离线策略没有调用大模型。真实模型适配器做过模拟协议测试。代码可控制独立 Chromium 的合成页面，不能接管个人桌面。Web 控制台只运行离线策略，供个人学习，未做登录或多用户隔离。模型和视觉实验从命令行显式启动。

## 从一条请求读代码

```mermaid
flowchart LR
  A[命令行或控制台] --> B[任务规格]
  B --> C[浏览器观测]
  C --> D[规则 / 学员 / 模型规划]
  D --> E{动作校验}
  E -->|查规则| F[条款检索]
  F --> C
  E -->|选座或试算| G[Playwright]
  G --> C
  E -->|结束| H[独立验收]
  H --> I[截图与 JSON]
  I --> J[跨版本重放]
```

从 [agent.run](booth/agent.py) 读循环，沿着 [浏览器执行](booth/browser.py) 找到[影院网页](booth/site/cinema.html)，最后看[验收器](booth/spec.py)与[回放器](booth/replay.py)。模型只提议操作，验收器根据页面重新计算结果。控制台接口在 [app.py](booth/app.py)。[CI](.github/workflows/check.yml) 不使用密钥。
