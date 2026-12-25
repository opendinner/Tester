# Tester 应用知识平台

Tester 通过 ADB、UIAutomator 和模型，在边界、覆盖率和停止条件约束下自主探索 Android 应用，沉淀页面、UI 元素、定位器、业务动作、规则和证据。

当前服务仍是最小 HTTP/SQLite 外壳，设备观察、探索控制器和知识运行时正在实现。

## 启动

```bash
python3 -m agent_service.cli serve
```

默认地址：`http://127.0.0.1:8787`。

## 当前接口

```bash
curl http://127.0.0.1:8787/health
curl -X POST http://127.0.0.1:8787/api/projects/tester/runs -H 'Content-Type: application/json' -d '{"goal":"探索指定模块","mode":"exploration","risk_level":"safe"}'
curl http://127.0.0.1:8787/api/runs/<run_id>
curl http://127.0.0.1:8787/api/runs/<run_id>/events
```

这些接口目前只管理运行记录，不代表设备探索已经实现。当前阶段的第一个可验收闭环是：连接目标设备、采集截图/UI dump、执行一个受控单步动作、保存前后证据，并更新探索项和覆盖率。
