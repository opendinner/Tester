# AI QA Agent

这是第一版最小服务外壳。当前不接入模型、不操作设备，先验证独立服务、外部调用和任务持久化。

## 启动

```bash
python3 -m agent_service.cli serve
```

默认地址是 `http://127.0.0.1:8787`，数据库保存在 `data/agent.db`。

## 调用示例

```bash
curl http://127.0.0.1:8787/health

curl -X POST http://127.0.0.1:8787/api/projects/wisty/runs \
  -H 'Content-Type: application/json' \
  -d '{"goal":"建立应用业务结构","mode":"discovery","risk_level":"safe"}'
```

返回 `run_id` 后查询：

```bash
curl http://127.0.0.1:8787/api/runs/<run_id>
curl http://127.0.0.1:8787/api/runs/<run_id>/events
```

当前支持启动、查询、暂停、恢复和停止任务。后续再接入 ADB、业务知识库、模型适配器和 MCP。
