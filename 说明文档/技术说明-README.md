# 高考志愿风险决策智能体

本项目是一个本地运行的高考志愿风险决策工具，包含本地录取数据库、结构化政策规则、候选过滤、候选级证据链、路径适配评分、A/B/C 候选池、交付审核，以及 OpenAI-compatible 云端 API 接入。

重要边界：本系统依赖云端大模型 API 生成完整分析。本地数据库只能提供历史数据检索支撑，不能替代模型推理、政策核查和人工复核。

## 快速启动

用户版不需要编辑 `.env`。先双击启动脚本，再到网页右上角 `API设置` 填写 Key 和模型名即可。

浏览器打开：

```text
http://127.0.0.1:8765/
```

Windows 推荐双击 `Windows-start.bat`；如果中文文件名在个别系统上显示异常，再使用英文文件名。

macOS 可以双击 `Mac启动.command`，首次可能需要执行：

```bash
chmod +x Mac启动.command
```

## 云端 API 配置

用户版默认只在网页右上角 `API设置` 中填写 API，不需要创建 `.env` 文件。

PackyCode / PackyAPI 中转站推荐注册地址：

```text
https://www.packyapi.com/register?aff=BROi
```

网页里默认预填 PackyAPI 的 OpenAI-compatible 网关：

```text
https://www.packyapi.com/v1
```

只需要填写 API Key、模型名；Tavily Key 可选，用于联网检索政策、院校官网、宿舍、评价、就业质量报告和周边企业线索。

`.env` 只适合管理员做服务器版部署时使用，普通用户不要改配置文件。

## 功能结构

- Web UI：Fluent/Mica 风格分类工作台，支持档案、提示词、咨询、API 设置、双排序推荐、来源核验和报告导出。
- 后端 API：`/api/chat`、`/api/recommend`、`/api/policy-search`、`/api/admission-query`、`/api/adi-assessment`、`/api/major-trend`、`/api/campus-insight`、`/api/report`。
- 本地录取数据库：用户版直接内置 `admission_clean.db`，启动时不需要再次解压。
- 本地一分一段表：当前已导入 2025 年最新可用官方表，覆盖 29 个省份；缺失省份会明确提示补充位次或回到官方表复核。旧年份暂不导入，后续做等位分/多年趋势时再补。
- 政策检索模块：按省份返回志愿模式、志愿数量和复核提示。
- 路径适配评分模块：按路径宽度、可达性、纠偏能力、损失可控四维等权换算为 100 分制，并明确展示公式。
- 冲稳保参考模块：基于历史位次/分数分档，只作参考；支持“录取概率优先”和“专业趋势+录取概率综合”两种排序口径。
- 分数换位次模块：用户只填分数时，优先查本地最新一分一段表；同分内部排序无法确定时采用累计人数作为保守位次。
- 报告生成模块：根据对话和检索结果生成复核报告，并支持打开 A4 打印页保存为 PDF。

## 数据与合规

系统输出必须遵守这些边界：

- 历史录取数据只反映往年投档/录取情况。
- 联网搜索只作为公开信息参考。
- 最终填报以当年省教育考试院和院校招生网正式发布为准。
- 不输出录取结果承诺、特殊渠道暗示、官方背书暗示或夸大准确性表述。
- 服务器版需要额外补充隐私政策、用户协议、日志脱敏、数据删除入口和限流。
- 当前后端只记录接口路径，不记录分数/位次/专业关键词；查询类接口带本地轻量限流。服务器版仍建议接入网关级限流和集中日志脱敏。

本地商业交付草案：

- `docs/privacy-policy-draft.md`：隐私政策草案。
- `docs/user-agreement-draft.md`：用户协议草案。
- `docs/data-source-governance.md`：数据来源治理说明。
- `licenses/SOURCES.md`：开源底座和融合项目来源说明。

## 目录结构

```text
server.py                本地 HTTP 服务和后端 API
advisor_modules.py       政策、路径适配评分、联网核验、报告生成等核心模块
decision_engine.py       候选过滤、证据库、政策表、报告审核拦截器
static/                  当前 Web UI
tests/                   后端模块测试
tools/data/              数据库重建工具
docs/                    合规、商业化和数据治理文档
licenses/                开源来源说明
admission_clean.db       本地历史录取数据库和一分一段表
```

## 项目来源

本项目底座基于开源项目：

- `ziqihe10-droid/xuefeng-agent`

原项目最新许可证为 AGPL v3，完整声明保留在 `LICENSE` 和 `licenses/SOURCES.md`。当前版本已去品牌化，删除人物式表达和玩梗入口，仅保留本地数据库、Web UI 和可复核的志愿辅助能力。若闭源商业分发，应先取得原作者单独商业授权；否则需要遵守 AGPL v3 的源码公开和署名要求。
