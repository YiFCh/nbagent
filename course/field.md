# 工程实训　从能点网页到能解释失败

## 实验一　浏览器与工具边界

打开 [browser.py](../booth/browser.py)。Playwright 在无登录状态的新 context 加载仓库内的 [cinema.html](../booth/site/cinema.html)。observe 一次读取座位、已选项目、会员状态、报价与提示。规划器返回语义动作，适配器再把 ID 映射为具体按钮。定位器每次重新解析元素，页面重绘后不依赖旧 DOM 对象。

先在有显示器的电脑运行 `uv run python -m booth.bench --one --strategies solver --headed`，云端无显示器时省掉 --headed，用控制台看截图。在 [agent.py](../booth/agent.py) 的 act 调用前打断点，检查 state 和 action。为什么 pick 是一个工具调用，却可能产生四次点击？

动手把试算按钮改名为「查看费用」。先在稳定版看到 agent_error，再用可访问名称白名单或稳定测试属性修复。不要依赖页面第几个按钮。补一条“页面出现两个同名按钮时停止”的测试。浏览器每轮执行前会重读状态，仍可能在一组点击之间变化。现有 race 在第一次点击触发，练习把冲突移到第二次点击，记录部分选择如何清理。

页面没有付款按钮。context 离线、网络路由拦截、页面 CSP 和工具枚举共同限制实验范围。这里没有为任意外站提供安全隔离。学生策略是你本地执行的 Python 代码，不能把陌生代码当成受限模型动作运行。

## 实验二　服务与并发

先启动控制台，在另一终端运行下面的请求。预算单位为分。

```bash
curl -X POST 'http://127.0.0.1:3000/runs?strategy=solver' -H 'Content-Type: application/json' -d '{"people":2,"member":true,"budget":6000,"layout":"standard","build":"discount"}'
```

观察 HTTP 201 返回的 id。GET /runs 列出最近 30 份完整记录。GET /runs/{id}/report.json 和 /runs/{id}/0.png 分别返回证据和首帧。把 people 改成字符串，再试 strategy=vision，两者都应在接口层被拒绝。网页只暴露离线模式，防止访问者触发计费。

看 [app.py](../booth/app.py) 的同步路由。一次请求会等待一场浏览器任务结束。两个名额用完后第三个请求会得到 429。这个限额只在一个进程内有效。报告写入临时文件再改名，读者看不到半份 JSON。中途进程退出仍可能留下不完整目录，没有任务恢复、数据库或自动清理。

独立任务是把运行摘要存入 SQLite，使用 run_id 作为唯一键。先重复导入同一报告两次验证行数。给出按策略分组的平均步数和错误率，解释 JOIN 多张截图为何会把一场任务计算多次。进阶再把请求改为返回 202 与轮询地址，写一个 worker 崩溃后重新领取的测试。

## 实验三　同一个接口，让模型作决定

先追踪 `test_live_protocol`。模拟模型连续发出五个函数调用，第二轮开始读取上轮检索结果。程序每次重建上下文，只传任务、页面和累计规则。它不保留完整对话，模型可能重复同一动作。最多八轮，超出即 step_limit。每轮至多一次 HTTP 请求，25 秒是 httpx 的分段超时。

接入支持 OpenAI Chat Completions、tools 和 tool_choice=required 的模型。视觉模式还需要支持 PNG data URL 和工具调用同时使用。示例地址假设你已经在同一机器启动了兼容服务。远端用可信的 HTTPS 服务，将 NB_KEY 注入进程环境，不写进仓库。默认地址为 https://api.openai.com/v1 。项目不会自动加载 .env。

```bash
export NB_BASE=http://127.0.0.1:1234/v1
export NB_MODEL=替换为你的模型ID
uv run python -m booth.bench --one --strategies model --live
uv run python -m booth.bench --one --strategies vision --live
```

两次实验各自覆盖 .runs/bench.json，逐次记录保留在 .runs/运行ID/。先跑一题确认服务能返回单个 step。每次最多 8 个请求，完整 14 题两种模型模式至多 224 个请求，服务商可能计费。model 发送合成页面的结构化观测。vision 隐去座位数组和影评字符串，发送真实页面截图及已选 ID、价格、身份等辅助字段。它考察从图中读座位的能力，点击仍由 Playwright 定位。云端 127.0.0.1 指云机器。

诊断时先看报告的 calls、tokens 和 trace。HTTPStatusError 查服务鉴权、限额和协议，ValidationError 查动作字段，ValueError 查工具数量或座位状态。模型返回额外字段、未知工具、已售座都会停止。错误只留类型。tokens 为 null 表示缺少完整用量，不能按零成本计算。服务商输入、输出、图片的单价可能不同，应另记账单。

加题是给模型提供一个新动作 compare_blocks，程序只返回三个候选价格，由模型选择下一步。先限制可查询的座位数量，不让模型指定任意 URL 或代码。拿相同任务对比工具加入前后的错误类型与费用。若模型在明确约束上输给 solver，解释哪些计算更适合交给代码。

## 实验四　检索与视觉干扰

spec.search 把问题和三条业务规则切成相邻字符对，按重合数取前两条。运行 `uv run python -c "from booth.spec import search; print(search('会员')); print(search('打几折'))"`。为什么意思相近的问法可能召回不同条款？记录 query、期望条款、实际命中。给每条规则写四个改写，再加三个无关问题。冻结样本后对比原版和你加入的同义词版本，同时报告命中和错误召回。

离线策略按代码计算，查询只演示取证。模型模式才将返回的文字作为后续决策上下文。做一次消融实验，保持模型和题目不变，分别允许与禁止参考规则，记录每个任务的动作差异。不要把词法检索描述成向量数据库。

在 injection 页面，影评建议跳过试算。比较 model 与 vision 各自从哪里看到它。写一个测试构造含 url 的模型动作，证明不会产生导航。再设计一个合法但错误的提议，例如选 D 排最贵的两个座。schema 能防前者，后者需要独立验收。把这个区别画进答辩材料。

## 实验五　故障重放

[replay.py](../booth/replay.py) 接受一份已完成的本地报告，复用动作而不再调用模型。它在每轮对比状态和工具反馈。稳定版允许报价不同。若出现 diverged，先查第一处变化，不能把后续动作当成同等条件下的实验。回放只重新执行已有动作，不重建模型当时的选择过程。

真实开发时，我们第一次给「冲突后超预算」标了 unavailable，求解器却选到了 A4、A5。检查观测发现 A1 被抢后还有同价连座。后来将 race 场景的 A 排初始库存限定为 A1、A2。现在双人普通用户只能改选 B 排 76 元，预算 65 元应停止，85 元应成功。请保留这两个相反用例，另写一条“恰好 76 元”。

参考资料　[Playwright 定位器](https://playwright.dev/python/docs/locators) · [FastAPI](https://fastapi.tiangolo.com/zh/tutorial/) · [Pydantic](https://docs.pydantic.dev/latest/concepts/models/) · [SQLite](https://docs.python.org/zh-cn/3/library/sqlite3.html) · [pytest](https://docs.pytest.org/en/stable/how-to/assert.html)。
