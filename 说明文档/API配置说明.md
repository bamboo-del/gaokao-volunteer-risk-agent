# API 配置说明

系统直接在网页右上角 `API设置` 里填写 Key。用户版不需要手动改配置文件。

## 网页里配置

1. 启动系统。
2. 打开 `http://127.0.0.1:8765/`。
3. 点击右上角 `API设置`。
4. 填写：
   - Base URL：`https://www.packyapi.com/v1`
   - API Key：从中转站复制的 Key
   - Model：从中转站复制的模型名
   - Tavily Key：可选，用于联网搜索来源
5. 保存后刷新页面。

推荐注册地址：

```text
https://www.packyapi.com/register?aff=BROi
```

## 各 Key 的作用

- `API Key`：云端模型 Key，用于 AI 咨询、追问、综合分析。
- `Model`：模型名，必须和中转站后台显示一致。
- `Base URL`：中转站地址，可以改成其他 OpenAI-compatible 地址。
- `Tavily Key`：联网搜索 Key，用于查找官网、招生计划、就业报告、宿舍和公开评价来源。

## 常见问题

如果提示 `云端 API 未配置`：

- 先检查 Key 有没有填。
- 再检查模型名是不是复制错。

如果提示 `model_not_found`、`无可用渠道`、`模型名不可用`：

- 说明当前填写的模型名在这个账号或分组下不能调用。
- 不要手填 `gpt-5.5` 这类猜测名称。
- 回到 PackyAPI / PackyCode 后台，复制页面上真实可用的模型名或 Model ID。
- 如果后台没有这个模型，就换成后台显示可用的模型后再点“保存并测试”。

如果提示 `Failed to fetch`：

- 先确认启动窗口没有关闭。
- 再确认地址是 `http://127.0.0.1:8765/`。
- 最后检查网络或 API 中转站是否可用。
