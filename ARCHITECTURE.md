# Tester 应用知识平台技术架构

## 1. 架构定位

本文描述目标架构。当前实现及缺口见 [PROGRESS.md](PROGRESS.md)，下一阶段验收范围见 [PRD §3.0](PRD.md#30-项目功能地图)。

Tester 是被 Agent 调用的应用事实与可执行测试知识平台。平台内包含一个与具体应用无关的受约束黑盒探索执行器，负责让模型在真实设备上逐步发现页面、功能树和业务语义；它不替代外部 Agent 的测试编排。

```text
Android 真机 → ADB/UIAutomator → 原始证据 → 页面/元素事实与 Page Object → 模型候选预期 → 正式预期确认 → Test Oracle/确定性断言 → 报告 → HTTP/MCP → 外部 Agent
```

## 2. 分层职责

### Skill 与 Tester 的接口

外部 Agent 按需加载 [tester-android](skills/tester-android/SKILL.md)。Skill 指导探索决策、证据解读和复盘，授权、设备执行、持久化校验仍由工具层负责。应用名称、控件和原始材料只随应用项目保存。

在项目级地图上线前，Runtime 提供轻量的运行交接记录。每轮可向 `projects/<package_name>/runs/<run_id>/handoff.json` 写入一次候选摘要，含项目、包名、应用版本、运行 ID、待办所需条件、来源证据和方法复盘。通过 `python -m agent_service.handoff` 校验并查询指定运行。它不能发布正式规则或替代地图。恢复时核对现场，不能直接回放。已有项目级地图时以已发布地图为准。

离线评估题与评分依据分开维护。评估读取指定的本地材料或脱敏样本，无设备副作用。样本评分衡量策略表现，不改变被测应用的验收结论。

### Device Adapter

封装设备连接、截图、UI dump、点击、输入、滑动、返回、等待和 Logcat。禁止上层直接拼接任意 ADB 命令。

### Collector

每次观察或操作生成不可变事件，保存前后截图、UI XML、日志、时间和设备信息。

### Exploration Controller

首次探索先建立页面和一级功能节点。续探先加载已验证的地图版本并检查待办条件。每个可执行的一级分支独立重新启动应用并核对起点，再深度优先探索。每轮只执行一个动作，记录覆盖率、预算与停止原因。

### Analyzer

分析页面指纹、语义页面名称、元素、无文本操作区域、定位器、页面跳转、状态差异和业务语义。模型只提供结构化解释和候选结论；截图文件名不参与页面命名。

### Policy Layer

校验项目范围、动作风险、重复动作、设备状态和人工确认要求。高风险操作默认阻断。

### Knowledge Store

SQLite 保存运行事件、覆盖率及其他知识实体。原始截图、UI dump、录屏和日志按运行隔离保存。

功能地图按 [PRD §3.0](PRD.md#30-项目功能地图) 实现。Runtime 读取项目级 `FEATURE_MAP.json`，按稳定功能 ID 合并增量、校验引用并保留历史版本。待办队列由节点进度和执行条件推导。校验通过后发布同一版本的 JSON 和 `FEATURE_MAP.md`，版本不一致时从有效 JSON 重建审阅版。SQLite 和单轮导出文件均不独立维护第二份功能树。

### Test Oracle / Assertion Engine

独立于事实知识和探索控制器，负责接收模型预期、导入或修订正式预期、生成和执行确定性断言，并接收模型的异常分析。事实知识描述实际行为；模型预期描述模型候选判断；正式预期描述经策划文档或人工矫正确认的应有行为。Oracle 不能把模型预期直接当成正式测试标准。

断言结果使用 `passed`、`failed`、`known_issue`、`suspected`、`inconclusive`。只有基于 `accepted_expected` 的断言可以返回确定的 `passed` 或 `failed`；基于 `model_expected` 的结果只能返回候选、`suspected` 或 `inconclusive`。确定性断言必须返回断言输入、实际值、预期值、比较结果和证据引用；模型分析必须返回理由、置信度和证据引用。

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
├── projects/<package_name>/
│   ├── FEATURE_MAP.json
│   ├── FEATURE_MAP.md
│   ├── runs/<run_id>/artifacts/
│   └── reports/
└── agent_service/  # 兼容现有 HTTP 外壳，逐步迁移
```

## 4. 探索状态与覆盖率

探索状态至少包含目标模块、当前页面、账号/数据状态、待探索项、已执行动作、覆盖率、开放假设、步数和停止原因。

覆盖率按页面、元素、跳转、业务动作和异常分支分别计算；测试覆盖率另按正式预期规则覆盖率、可执行断言覆盖率和已执行断言覆盖率计算。页面覆盖率不能替代业务或测试覆盖率。系统不输出“完全理解”，只输出各类覆盖率和未覆盖项。

探索流程为加载或建立地图 → 筛选可执行待办 → 重启并核对分支起点 → 深度优先探索 → 保存进度与停止原因 → 选择下一项。页面签名结合 Activity、可见语义、定位器和结构特征。单纯的参数变化记录为状态。进度值及恢复规则沿用 PRD 第 3.0 节。

## 5. 数据分层

- **L0 原始证据**：截图、UI dump、Logcat、录屏和原始操作参数。
- **L1 观察事实**：页面指纹、控件属性、文本、坐标、前后差异和设备状态。
- **L2 语义推断**：页面名称、控件语义、业务动作、对象和规则候选。
- **L3 已确认知识**：经验证的可复用动作及按 PRD 第 4.1 节确认的正式预期。单次观察不能直接成为规则。

高层结论不能覆盖低层证据。

## 6. 探索循环

### 6.1 单轮调用契约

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

### 6.2 执行与停止

```text
读取状态 → 选择待探索项 → 生成候选动作 → 策略校验 → 执行单步 → 采集证据 → 更新知识与覆盖率 → 生成新待探索项 → 判断停止
```

停止策略包括覆盖率达标、无新信息、风险阻断、超出步数/时间、设备不可恢复和重复动作阈值。

## 7. 模型调用协议

输入包括截图、UI 树、页面候选、最近事件、探索目标、待探索项和相关知识。输出包括一个候选动作、预期观察、页面/元素解释、规则假设、置信度和建议的新探索项。

模型不直接访问数据库、执行 shell 或提交永久知识。Runtime 校验后才写入观察、模型预期或候选知识。正式预期来源与确认流程见 PRD 第 4.1 节。

模型探索使用受限动作空间，而不是让模型自由生成脚本。动作协议至少包含：`action_type`、`target`、`parameters`、`expected_change`、`verification_signals`、`reason`、`confidence`。`target` 必须引用 UI 树中的稳定属性或已发布定位器；无法定位时只能返回 `needs_observation`，不能退化为任意坐标点击。控制器按“未验证元素 → 未覆盖跳转 → 状态恢复”的优先级生成待探索项，模型每轮只选择其中一项。

## 8. 业务动作解析

```text
业务动作 + 参数 → 匹配当前页面 → 选择定位器 → 生成低层步骤 → 策略校验 → 执行并采集证据
```

## 9. 项目隔离与恢复

每个请求必须携带 `project_id`。Runtime 核对运行所绑定的包名，按项目和应用隔离知识、设备配置、账号、证据与报告。进程重启后先读最后有效的项目地图，再用运行事件核对未完成操作。若动作可能已执行，先重新观察，避免重复执行。

## 10. 演进顺序

1. 设备适配、证据采集和单步执行。
2. 按 PRD 第 3.0 节实现项目级功能地图、增量合并和断点续探，复用页面、元素、定位器与覆盖率模型。
3. 受约束自主探索循环，生成 Page Object 和操作路径。
4. 模型候选预期、正式预期确认、预期差异记录与 Test Oracle 确定性断言。
5. 模型辅助异常分析、问题记录和复现路径。
6. 知识 Runtime 查询与受控执行。
7. 稳定后提供 MCP 工具。

