# Tester 应用知识平台技术架构

## 1. 架构定位

Tester 是被 Agent 调用的应用知识平台。平台内包含一个受约束的探索执行器，负责让模型在真实设备上逐步发现页面和业务语义；它不替代外部 Agent 的测试编排。

```text
Android 真机 → ADB/UIAutomator → 设备与证据采集 → 探索控制器 → 页面/业务分析 → 项目知识库 → HTTP/MCP → 外部 Agent
```

## 2. 分层职责

### Device Adapter

封装设备连接、截图、UI dump、点击、输入、滑动、返回、等待和 Logcat。禁止上层直接拼接任意 ADB 命令。

### Collector

每次观察或操作生成不可变事件，保存前后截图、UI XML、日志、时间和设备信息。

### Exploration Controller

维护探索目标、待探索项、当前状态、覆盖率、步数、时间和停止条件。每轮只选择并执行一个动作。

### Analyzer

分析页面指纹、元素、定位器、页面跳转、状态差异和业务语义。模型只提供结构化解释和候选结论。

### Policy Layer

校验项目范围、动作风险、重复动作、设备状态和人工确认要求。高风险操作默认阻断。

### Knowledge Store

SQLite 保存实体、事件、覆盖率和版本；文件目录保存截图、UI dump、录屏和日志；可审阅知识包使用 YAML/JSON 并进入 Git。

### Knowledge Runtime

向外部 Agent 提供知识查询、覆盖率查询、业务动作解析和受控执行。

### API / MCP Adapter

只负责协议适配、鉴权、参数校验和调用 Runtime，不直接修改知识库。

## 3. 推荐目录

```text
tester_mcp/
├── knowledge_builder/{device,collector,exploration,analyzer}
├── knowledge_runtime/{query.py,action_resolver.py,executor.py}
├── knowledge_store/{db.py,repositories.py,migrations/}
├── policy/{risk.py,coverage.py,stop.py}
├── api/
├── projects/tester/{business,artifacts,reports}
└── agent_service/  # 兼容现有 HTTP 外壳，逐步迁移
```

## 4. 探索状态与覆盖率

探索状态至少包含目标模块、当前页面、账号/数据状态、待探索项、已执行动作、覆盖率、开放假设、步数和停止原因。

覆盖率按页面、元素、跳转、业务动作和异常分支分别计算。系统不输出“完全理解”，只输出各类覆盖率和未覆盖项。

## 5. 数据分层

- **L0 原始证据**：截图、UI dump、Logcat、录屏和原始操作参数。
- **L1 观察事实**：页面指纹、控件属性、文本、坐标、前后差异和设备状态。
- **L2 语义推断**：页面名称、控件语义、业务动作、对象和规则候选。
- **L3 已确认知识**：经过证据验证或人工确认的规则和可复用动作。

高层结论不能覆盖低层证据。

## 6.1 单轮调用契约

```text
ObservationContext
  → ModelDecision
  → PolicyValidation
  → ToolExecution
  → PostObservation
  → KnowledgeUpdate
```

`ObservationContext` 包含截图、UI 树、Activity、当前页面候选、最近事件、待探索项、目标和风险限制。`ModelDecision` 只能包含一个结构化动作、预期观察、理由、假设和置信度。`PolicyValidation` 负责拒绝任意 shell、危险动作、非唯一定位和重复动作。`ToolExecution` 负责调用 ADB/UIAutomator2 并返回前后证据。`KnowledgeUpdate` 只追加观察和候选知识。

工具层接口示例：

```text
observe() -> screenshot, ui_tree, activity, device_state
tap(target) -> before, after, evidence_refs
input_text(target, text) -> before, after, evidence_refs
press_back() -> before, after, evidence_refs
```
## 6. 探索循环

```text
读取状态 → 选择待探索项 → 生成候选动作 → 策略校验 → 执行单步 → 采集证据 → 更新知识与覆盖率 → 生成新待探索项 → 判断停止
```

停止策略包括覆盖率达标、无新信息、风险阻断、超出步数/时间、设备不可恢复和重复动作阈值。

## 7. 模型调用协议

输入包括截图、UI 树、页面候选、最近事件、探索目标、待探索项和相关知识。输出包括一个候选动作、预期观察、页面/元素解释、规则假设、置信度和建议的新探索项。

模型不直接访问数据库、执行 shell 或提交永久知识。Runtime 校验后才写入观察或候选知识。

模型探索使用受限动作空间，而不是让模型自由生成脚本。动作协议至少包含：`action_type`、`target`、`parameters`、`expected_change`、`verification_signals`、`reason`、`confidence`。`target` 必须引用 UI 树中的稳定属性或已发布定位器；无法定位时只能返回 `needs_observation`，不能退化为任意坐标点击。控制器按“未验证元素 → 未覆盖跳转 → 状态恢复”的优先级生成待探索项，模型每轮只选择其中一项。

## 8. 业务动作解析

```text
业务动作 + 参数 → 匹配当前页面 → 选择定位器 → 生成低层步骤 → 策略校验 → 执行并采集证据
```

## 9. 项目隔离与恢复

每个请求必须携带 `project_id`。项目拥有独立知识、设备配置、账号、数据库、证据和报告目录。进程重启后从探索快照和事件恢复，不依赖对话上下文。

## 10. 演进顺序

1. 设备适配、证据采集和单步执行。
2. 探索目标、覆盖率和停止策略。
3. 页面/元素/定位器数据模型。
4. 受约束自主探索循环。
5. 模型语义分析和业务动作生成。
6. 知识审阅、版本和问题记录。
7. 最后提供 MCP 工具。

