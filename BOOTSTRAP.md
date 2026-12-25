# Agent 接入协议

本文件用于让新的对话、模型或 Harness 快速接手项目。

## 启动步骤

```text
1. 读取 PROJECT.md
2. 读取 project.yaml
3. 读取 ARCHITECTURE.md 的总体架构和当前实现范围
4. 读取 PROGRESS.md 的当前状态和下一步
5. 读取 AGENTS.md 的工作规则
6. 生成 Bootstrap Context
7. 先确认理解，再执行用户任务
```

## Bootstrap Context 模板

```json
{
  "project_id": "wisty",
  "current_phase": "mcp_adapter",
  "completed": [],
  "next_step": "",
  "architecture_rules": [],
  "active_task": null,
  "open_questions": []
}
```

## 接入确认模板

```text
项目：wisty
目标：业务理解型自主探索测试 Agent
当前阶段：MCP 适配层
已完成：PRD、架构文档、HTTP 服务外壳、SQLite 任务持久化
下一步：实现 MCP 工具并连接当前 Core Service
规则：不依赖对话上下文，MCP 只做控制层，知识和任务状态保存在外部系统
未决问题：MCP SDK 选型和 Codex 的本地接入方式
```
