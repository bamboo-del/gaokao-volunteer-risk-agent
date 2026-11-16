# 高考志愿风险决策智能体

一套本地运行的高考志愿辅助决策系统，覆盖档案录入、连续咨询、冲稳保推荐、候选证据核验，以及基础版/深度版 PDF 报告。

## 核心能力

- 考生档案：省份、选科、分数、位次、专业、地域、预算、读研与考公目标。
- 连续咨询：结合档案与历史对话进行上下文分析。
- 推荐分档：冲刺、匹配、保底、待核验候选，展示位次差、专业关系与大类分流风险。
- 证据核验：招生计划、章程、校区、学费、选科、体检、语种、保研和就业信息。
- 本地生活数据：宿舍和校内设施直接读取本地数据库。
- 报告交付：基础版与深度版差异化报告，应用内预览并下载真实 PDF。
- 模型配置：支持千问、DeepSeek、豆包、小米 MiMo 及其他 OpenAI 兼容 API；主分析模型和联网模型可独立配置。

## 源码入口

- [服务端](server.py) 和 [推荐决策引擎](decision_engine.py)
- [咨询模块](advisor_modules.py) 和 [PDF 生成](pdf_export.py)
- [前端](static)、[导入示例](import_chongqing_2025_context.py) 和 [测试](tests)
- [使用说明](先看我-用户使用说明.md) 和 [数据来源](DATA-SOURCES.md)

仓库文件树包含后续的重庆本地数据导入与核验代码。历史发布包对应 v1.0.0。源码目录仅提供程序和文档，数据库请使用有权使用的数据，或参考下方历史发布包。

## 下载完整运行版

完整本地数据库约 1.64GB，超过 GitHub 普通文件限制。请在仓库右侧 **Releases** 下载：

- `gaokao-volunteer-risk-agent-full-v1.0.0-windows.zip`：包含完整数据库、宿舍数据、Windows 便携 Python 和全部程序。
- 对应 `.sha256.txt`：用于校验下载文件完整性。
- `gaokao-volunteer-risk-agent-source-v1.0.0.zip`：独立源码包，不包含 API Key。

Windows 用户完整解压后双击 `Windows-start.bat` 即可运行。API Key 由使用者在系统右上角自行配置。

## 本地开发

```bash
python server.py
```

打开：`http://127.0.0.1:8765/`

运行测试：

```bash
python -m unittest discover -s tests -v
```

## 数据与使用边界

- 历史录取数据只用于往年参考，不能作为录取承诺。
- 最终填报必须以省教育考试院、院校招生网、当年招生章程和正式招生计划为准。
- 数据来源与许可证说明见 [licenses/SOURCES.md](licenses/SOURCES.md) 和 [数据来源说明](说明文档/数据来源说明.md)。
- 压缩包与源码均不包含 API Key、浏览器配置或用户个人信息。

## 许可证与署名

本项目是 `ziqihe10-droid/xuefeng-agent` 的衍生改造版本，按原项目要求采用 [GNU AGPL v3](LICENSE) 发布，并保留 [原作者署名与上游许可说明](licenses/UPSTREAM-NOTICE.md)。商业使用请遵守原项目许可证及单独商业授权要求。
