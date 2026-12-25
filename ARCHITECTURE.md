# AI QA Agent 技术架构文档

## 1. 文档定位

本文档描述 AI 业务理解型自主探索测试工程师的技术架构。当前采用 MCP 先行的方式，在 Codex 中通过对话调用服务，后续逐步实现独立的 Agent Runtime。

当前阶段优先验证架构、接口和外部持久化，不优先实现完整自主探索能力。

## 2. 总体目标

构建一个不依赖 Codex 对话上下文的测试 Agent。Agent 的连续性来自外部项目数据库、业务知识、任务状态、事件日志和测试证据。

核心能力包括：

- 通过对话启动和管理测试任务。
- 读取 Android 设备状态并执行操作。
- 建立产品和业务理解框架。
- 按业务模块持续探索。
- 记录事实、推测、假设和缺陷。
- 中断后恢复任务。
- 通过业务插件支持不同应用。

## 3. 总体架构

```text
┌──────────────────────────────────────────────┐
│              Codex / 外部 MCP 客户端          │
│  自然语言任务、状态查询、人工干预、报告查看    │
└──────────────────────┬───────────────────────┘
                       │ MCP
┌──────────────────────▼───────────────────────┐
│                   MCP Server                  │
│  工具定义、参数校验、权限检查、结果摘要        │
└──────────────────────┬───────────────────────┘
                       │ Core Service API
┌──────────────────────▼───────────────────────┐
│              AI QA Agent Core                 │
│  项目管理 / 任务管理 / 记忆 / 报告 / 风险策略  │
└───────────┬───────────┬───────────┬──────────┘
            │           │           │
     ┌──────▼─────┐ ┌───▼────────┐ ┌▼─────────────┐
     │设备适配层  │ │模型适配层  │ │业务插件层    │
     │ADB/UIA    │ │Model API   │ │Wisty 等项目  │
     └──────┬─────┘ └────────────┘ └──────────────┘
            │
     ┌──────▼───────────────────────────────────┐
     │ Android 真机 / 模拟器                     │
     └──────────────────────────────────────────┘

外部持久化：SQLite 运行库 + Git 业务知识 + 证据文件存储
```

## 4. 分层职责

### 4.1 Codex / MCP 客户端

负责以对话形式发起命令、查看运行状态、查询知识和进行人工干预。Codex 不保存 Agent 长期上下文，也不负责长时间运行任务。

### 4.2 MCP Server

负责把 MCP 工具调用转换为 Core Service 调用。它是外部控制层，不承载完整的自主探索逻辑。

职责包括：

- 暴露工具名称和参数 Schema。
- 校验项目 ID、任务 ID和风险等级。
- 调用核心服务。
- 返回摘要、ID、状态和报告路径。
- 避免向 Codex 一次性返回过大的历史和证据内容。

### 4.3 AI QA Agent Core

负责通用测试工作流和持久化，不绑定具体应用：

- 项目管理。
- 任务生命周期管理。
- 观察、规划、操作、验证循环。
- 上下文包组装。
- 业务知识检索。
- 事件写入和状态快照。
- 缺陷和报告管理。
- 暂停、恢复和错误处理。

### 4.4 设备适配层

第一版使用 ADB，后续可接入 UIAutomator2 或其他设备控制实现。

统一提供：

```text
connect()
get_device_info()
get_screenshot()
dump_ui()
tap(x, y)
swipe(...)
input_text(text)
press_back()
wait(seconds)
get_logcat()
```

### 4.5 模型适配层

通过统一接口接入外部模型。模型每次调用都是无状态请求，只接收由系统生成的上下文包。

```python
class ModelProvider:
    def decide(self, context_packet):
        """Return a validated structured decision."""
```

模型只输出决策、观察摘要、事实、假设和下一步目标。模型不得直接写数据库，所有输出由 Core 校验后保存。

### 4.6 业务插件层

每个应用拥有独立业务包。业务插件提供业务语义，不写死全部测试步骤。

```python
class BusinessPlugin:
    def get_product_profile(self): ...
    def get_user_roles(self): ...
    def get_business_entities(self): ...
    def get_initial_modules(self): ...
    def interpret_state(self, observation): ...
    def generate_business_hypotheses(self, state): ...
    def validate_business_result(self, before, action, after): ...
    def classify_defect(self, issue): ...
    def assess_severity(self, issue): ...
```

## 5. MCP 工具设计

第一版只提供任务、知识和报告控制工具：

```text
qa_project_list
qa_project_get
qa_run_start
qa_run_status
qa_run_pause
qa_run_resume
qa_run_stop
qa_run_intervene
qa_knowledge_query
qa_knowledge_propose_change
qa_knowledge_review_change
qa_report_get
```

长任务必须采用异步模式：

```text
qa_run_start → 立即返回 run_id
qa_run_status → 查询进度
qa_run_pause / resume → 控制执行
qa_report_get → 获取结果
```

MCP 工具不直接修改数据库，所有写入必须经过 Core Service 的业务校验和事件审计。

## 6. 任务生命周期

```text
created → running → paused → running → completed
                    │                 │
                    ├── failed        └── stopped
                    └── waiting_confirmation
```

每次状态变化都写入事件表。进程重启后，通过任务快照和设备实际状态恢复，而不是依赖模型历史对话。

## 7. 无上下文调用机制

```text
读取设备当前状态
    ↓
读取项目和任务状态
    ↓
检索相关业务知识、历史缺陷和开放假设
    ↓
组装本轮 context_packet
    ↓
调用模型一次
    ↓
校验结构化决策
    ↓
执行动作并采集证据
    ↓
保存事件、事实、假设和状态快照
```

模型上下文不是长期记忆。长期记忆由外部系统保存。

## 8. 持久化与版本管理

### 8.1 Git

管理人工确认、可评审的项目资产：

- 业务规则。
- 产品认知。
- 业务插件代码。
- 风险策略。
- Prompt、Schema 和报告模板。

### 8.2 SQLite

管理运行时数据：

- 项目和任务。
- 操作事件。
- 页面观察。
- 探索进度。
- AI 推测和测试假设。
- 缺陷、人工反馈和知识变更申请。

### 8.3 文件或对象存储

保存截图、录屏、Logcat、UI dump 和生成报告。数据库保存路径、哈希和关联事件。

每次运行绑定：

```text
project_id
knowledge_git_revision
plugin_git_revision
app_version
device_serial
```

## 9. 项目隔离

```text
projects/
├── wisty/
│   ├── project.yaml
│   ├── business/
│   ├── data/qa.db
│   ├── artifacts/
│   ├── reports/
│   └── runs/
└── another_app/
    ├── project.yaml
    ├── business/
    ├── data/qa.db
    ├── artifacts/
    ├── reports/
    └── runs/
```

每个 API 请求都必须包含 `project_id`。项目之间不得共享业务知识、任务、缺陷和证据。设备和测试账号也应绑定到项目配置。

## 10. 人工调整机制

人工调整不覆盖原始观察，而是创建知识变更请求：

```text
AI 推测
  ↓
人工查看证据
  ↓
提出修正
  ↓
审批
  ↓
生成新版本业务知识
  ↓
后续任务加载新版本
```

任务干预与永久业务规则分开：

- “跳过会员模块”只影响当前任务。
- “失败消息不扣额度”进入业务知识，影响后续任务。

## 11. 当前实现范围

当前代码是最小服务外壳，位于：

```text
agent_service/
├── cli.py
├── server.py
├── db.py
└── __init__.py
```

已实现：

- 本地 HTTP 服务。
- `/health` 健康检查。
- 创建任务。
- 查询任务。
- 查询事件。
- 暂停、恢复和停止任务。
- SQLite 持久化。

暂未实现：

- MCP 协议适配器。
- ADB 设备控制。
- 模型调用。
- 业务知识加载。
- 自主探索循环。
- Web 控制台。

## 12. 演进顺序

```text
阶段 1：MCP Server + 现有 Core 外壳
阶段 2：Codex 中启动、查询、暂停和恢复任务
阶段 3：项目知识查询、探索计划和人工审批
阶段 4：ADB 观察与证据采集
阶段 5：模型适配器和结构化决策
阶段 6：单模块受控探索和业务认知报告
阶段 7：候选问题验证、复现和缺陷报告
阶段 8：独立 Runtime、定时任务和多平台调用
```

## 13. 架构约束

1. MCP 是控制接口，不是核心 Agent 逻辑。
2. Codex 不是长期记忆，也不是生产运行环境。
3. 原始观察事件不可覆盖。
4. AI 推测不可自动升级为确认事实。
5. 每次运行必须绑定知识和插件版本。
6. 高风险动作需要风险策略或人工确认。
7. 业务插件可替换，通用 Core 不应绑定 Wisty 逻辑。

## 14. 首个产品闭环

第一版不直接运行无边界的全应用探索，而是围绕一个核心业务模块完成受控的人机协作闭环：

```text
用户指定模块和目标
        ↓
Agent 读取业务知识并生成探索计划
        ↓
人工确认计划、范围和风险
        ↓
Agent 执行有限探索
        ↓
生成业务认知与探索报告
        ↓
人工审阅并修正知识
        ↓
决定继续探索、进入复现或结束任务
```

首个核心交付物是探索报告，而不是“发现所有 Bug”的承诺。报告必须区分已探索范围、已确认事实、待确认假设、候选问题、证据和未覆盖范围。
