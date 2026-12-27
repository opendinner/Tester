# Agent 接入协议

新 Agent 接入 Tester 时，先读取 `PROJECT.md`、`ARCHITECTURE.md`、`PRD.md`、`PROGRESS.md`、`project.yaml` 和 `AGENTS.md`。

## Bootstrap Context

```json
{
  "project_id": "tester",
  "product": "application_knowledge_platform",
  "current_phase": "device_observation_and_exploration_controller",
  "completed": ["product_architecture_baseline", "http_sqlite_shell", "exploration_rules", "adb_observation_and_single_step_execution", "feature_map_requirements"],
  "next_step": "implement_project_feature_map_and_resume",
  "active_task": null,
  "open_questions": ["legacy_map_migration", "cross_run_feature_matching"]
}
```

## 接入确认模板

```text
项目：tester
目标：构建可被 Agent 调用的应用事实、测试预期、断言与证据平台
当前阶段：阶段 1，设备观察与受约束单轮探索
已完成：基础设备观察、单步探索、单轮导出、项目功能地图需求定义
下一步：按 PRD 第 3.0 节实现项目级功能地图和断点续探
规则：模型不能直接执行任意命令或修改知识；所有探索必须有目标、边界、证据和停止条件
未决问题：旧地图迁移和跨轮功能匹配的实现与验证
```
