# 来源说明

## 当前产品名称

高考志愿风险决策智能体

## 开源底座

- Repository: https://github.com/ziqihe10-droid/xuefeng-agent
- License: AGPL v3（原项目最新 README 已声明 AGPL v3；商业使用需取得原作者单独授权或满足 AGPL 开源义务）
- 保留文件：`LICENSE`

## 当前改造

- 去除原项目人物式品牌、玩梗入口和拟人化表达内容。
- 保留本地录取数据库、浏览器 UI、轻量 Python HTTP 服务。
- 新增 Web UI、政策检索、四维路径适配评分、报告生成、服务端 OpenAI-compatible API 代理。
- 云端大模型 API 作为完整分析的必需配置；本地数据库仅作为历史数据检索支撑。

## 已导入数据来源

- 雪峰 Agent 最新公开数据包：`admission_clean.db.gz`
  - 仓库：https://github.com/ziqihe10-droid/xuefeng-agent
  - 本地状态：已同步 `origin/master` 数据包，并保留后续自建一分一段表。
  - 用途：本地 `admission` 表，作为 2024-2025 历史投档/录取参考数据底座。
  - 注意：历史投档/录取数据不代表当年录取结果，最终仍需回到各省教育考试院和院校招生网复核。
- 山东省教育招生考试院：`2025年夏季高考文化成绩一分一段表.xls`
  - 页面：https://www.sdzk.cn/NewsInfo.aspx?NewsID=6943
  - 文件：https://www.sdzk.cn/Floadup/file/20250625/6388646133710894671069456.xls
  - 用途：本地 `score_segments` 表，用于山东 2025 分数换算保守累计位次。

## 可继续融合的外部项目

这些项目当前仅作为架构参考，尚未直接复制代码或知识库内容：

- https://github.com/Zylcyl/gaokao-advisor
- https://github.com/Eric-Yibo-Shen/zhangxuefeng-skillset
- https://github.com/alchaincyf/zhangxuefeng-skill
- https://github.com/jnMetaCode/agency-agents-zh

如后续复制其代码、提示词或知识库内容，需要按各自许可证补充署名与文件级来源。
