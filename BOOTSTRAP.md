# Agent 接入协议

新 Agent 接入 Tester 时，先读取 `PROJECT.md`、`ARCHITECTURE.md`、`PRD.md`、`PROGRESS.md`、`project.yaml` 和 `AGENTS.md`。

## Bootstrap Context

```json
{
  "project_id": "tester",
  "product": "application_knowledge_platform",
  "current_phase": "device_observation_and_exploration_controller",
  "completed": ["product_architecture_baseline", "http_sqlite_shell", "exploration_rules"],
  "next_step": "implement_adb_observation_and_single_step_execution",
  "active_task": null,
  "open_questions": ["adb_access", "uiautomator_collection", "first_exploration_module"]
}
```

## 接入确认模板

```text
项目：tester
目标：构建可被 Agent 调用的应用业务与 UI 知识平台
当前阶段：设备观察与受约束自主探索控制器
已完成：产品/架构基线、HTTP 服务外壳、SQLite 事件持久化、探索规则定义
下一步：实现 ADB 观察、证据采集、单步动作和覆盖率记录
规则：模型不能直接执行任意命令或修改知识；所有探索必须有目标、边界、证据和停止条件
未决问题：ADB 访问、UI dump 方式、首个探索模块
```
