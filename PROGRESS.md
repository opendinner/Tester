# Tester 项目实现进度

更新时间：2026-12-27

## 当前阶段
**阶段 1，设备观察与受约束单轮探索。** 下列能力按通用 CLI 和 HTTP 服务记录。单次真机脚本的扩展能力另列。

## 已完成
- [x] 需求与规则分离：`PRD.md`、`AGENTS.md`
- [x] 记录 observations、knowledge、expectations、assertions 的 SQLite 表
- [x] HTTP 写入与查询接口
- [x] HTTP 断言记录按调用方提供的 `expected_source` 标记做相等比较，保存输入与结果。尚未核验正式预期绑定，不能据此签发正式测试结论
- [x] 本地 Platform Tools 安装并识别设备 `911ad916`
- [x] ADB Device Adapter：启动应用、采集 UIAutomator XML、截图、单步点击和返回
- [x] 逐个尝试一级入口，按优先级选择一个定位器，比较界面 XML
- [x] 生成候选预期，CLI 的 `accept` 可在人工核对后标记为 `accepted`，当前会原地修改指定文件
- [x] 沉淀业务动作到 UI locator 的映射
- [x] 定义项目级 JSON 地图与 Markdown 审阅版需求。当前只导出单轮 `exploration.json`、`FEATURE_MAP.md` 和相关知识文件
- [x] 页面语义命名：使用 Activity、可见文本和 content-desc 生成页面名称，不再使用截图文件名
- [x] 建立通用语义功能树：一级功能、子入口、深度和停止原因分层记录
- [x] 每个一级入口操作前重新发起应用启动，尚未验证是否回到相同起点
- [x] CLI 支持点击预算。`--depth` 目前仅决定是否记录第二层入口

## 当前未完成
- [ ] 优先实现 [PRD §3.0](PRD.md#30-项目功能地图) 的 `FEATURE_MAP.json`、同版本 Markdown 生成与跨轮续探
- [ ] 更完整的真实 Device Adapter（滑动、文本输入、日志）
- [ ] 校验一级分支起点，按节点待办深度优先探索并支持多层恢复与去重
- [ ] 页面语义识别增强：合并视觉区域、无文本控件和容器级功能，降低 UIAutomator 漏识别
- [ ] 自动 Page Object 生成器和多策略定位验证
- [ ] 文档导入、预期版本差异及正式断言绑定校验
- [ ] AI 异常分析和证据文件采集
- [ ] MCP 适配层

## 验证
已完成 Python 语法编译检查；已在 `com.gamestar.perfectpiano` 真机样例上验证 Splash 等待、项目目录产物和首屏一级入口采集。当前样例暴露出无文本钢琴区域、弹层状态和分支恢复仍需增强。

## 2026-12-27 真机探索记录
本次仅运行真机测试。详见 [功能地图](projects/com.gamestar.perfectpiano/FEATURE_MAP.md) 与 [阶段报告](projects/com.gamestar.perfectpiano/reports/PerfectPiano-20261227.html)。40 组观察，首页九个入口均已操作。限制为离线、手机时间偏差及已有存储权限拒绝状态。下一步在联网且校时的设备复测，另验证录音权限分支与读屏体验。未引入正式验收规则。

## 2026-12-27 功能地图需求与规则
已对照 CLI 和探索器核对输出路径。当前通用探索器按单轮重写同名文件，尚无项目级合并与恢复能力。本次仅更新文档。下一步先保留旧地图，再以两轮探索验证同版渲染、ID 复用、证据追溯和条件恢复后的续探。

## 2026-12-27 一致性复核
已统一接入说明与项目配置中的阶段、下一步和运行目录约定。用模拟页面在临时目录核实单轮导出，未生成项目级 `FEATURE_MAP.json`。本地 HTTP 与内存数据库验证显示，`resume` 只改变状态并记录事件。即使没有正式预期记录，提交 `accepted_expected` 来源标记且两值相等也会返回 `passed`。正式验收前须补齐绑定校验。两轮续探仍待实现和验证。
