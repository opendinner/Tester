# 功能地图和运行交接

## 选择历史来源

按项目和包名隔离，读取与目标有关的最少材料。优先通过项目 Runtime 查已发布地图。若只有手写 FEATURE_MAP.md，保留原文和引用，辅以同包运行摘要，差异标待复核。旧 CLI 的 exploration.json、ai_memory.json 和单步事件都是单轮线索。没有新版 Runtime 时不手改正式地图。

按功能组织节点，按页面与状态记录路径。同一功能可以有多个入口，改名保留稳定 ID，同页数值变化记录为变量。无证据的关联只记候选。新知识先标 observed、inferred 或 needs_review，附运行与观察引用。pending 表示尚未开始且可执行，partial 表示仍有可执行项，blocked 表示剩余项均受阻，exhausted 只表示当前范围内没有待办。不能从进度推出业务通过。

## 使用 Tester 运行交接工具

适用于带 project.yaml 及 agent_service.handoff 的 Tester 根目录。使用项目 Python，以下为示例参数，替换包名与运行 ID。工具仅处理本地候选摘要，不触发设备动作。先查看目录中的历史运行，选取与目标有关的运行，避免猜测最后修改时间。

```text
python -m agent_service.handoff show --project-id tester --package org.example.app --run run01
python -m agent_service.handoff show --project-id tester --package org.example.app --run run01 --available network
python -m agent_service.handoff save --project-id tester --package org.example.app --run run01 --input draft.json
```

save 仅用于用户要求留存结果的运行，输入为 UTF-8 JSON 文件，运行目录必须已经存在。示例中的相对路径要替换为运行内已有证据。每条待办和复盘都引用本轮文件。优先使用可复查的截图、XML 和事件，不把输入草稿本身作为证据。

```json
{
  "project_id": "tester",
  "package_name": "org.example.app",
  "run_id": "run01",
  "app_version": "1.0",
  "stop_reason": "本轮预算到限",
  "pending": [
    {"feature_id":"library","goal":"复核内容加载","requires":["network"],"evidence":["artifacts/01.xml"]}
  ],
  "review": [
    {"finding":"只有稳定帧，无法判断短时提示","next_check":"补采早期帧并比较","evidence":["artifacts/01.xml"]}
  ]
}
```

show 按记录顺序列出条件已满足和仍受阻的待办。默认未确认任何额外条件，--available 可重复传入已现场验证的条件名。条件过滤没有授权含义。重新核实版本、页面、预算与风险。中断前动作结果不明时先观察。若出现新证据，在新运行中保存摘要。用户只要报告时无需为建立摘要而重跑。
