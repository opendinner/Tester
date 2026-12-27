# Tester 应用事实与可执行测试知识平台

Tester 通过 ADB、UIAutomator 和模型，在边界、覆盖率和停止条件约束下自主探索运行时指定的 Android 应用，沉淀页面、UI 元素、定位器、业务动作、事实、正式预期、断言和证据。平台不绑定某个固定应用。

核心主链是：真实设备观察 → 页面事实/Page Object → `model_expected` → 文档或人工确认的 `accepted_expected` → 确定性断言 → 结果与证据报告。

## 从 Skill 开始

[tester-android](skills/tester-android/SKILL.md) 是通用方法入口。它按任务加载探索、应用记忆、判定、报告和经验验证策略。应用特有知识与原始材料保留在 `projects/<package_name>/`。新会话可这样调用：

> $tester-android 只复核完美钢琴上次测试的证据，列出离线仍能做的下一步，不操作手机。

> $tester-android 测试已连接设备上的目标应用，先确认目标和范围，最后给出有证据的风险与未测项。

仓库内可直接指定 SKILL.md 路径。需要自动发现时，将 Codex 用户技能目录的 `tester-android` 指向本仓库的 `skills/tester-android`。本机 Windows 使用目录联接，仓库移动后需更新。Skill 只提供操作方法，真机输入仍依赖受控适配器。当前能力见 [进度](PROGRESS.md)。

## 读取交接与验证

以下命令在项目根目录运行。第一条依赖本地示例数据，读取待办和复盘，不操作手机。保存格式见 [应用记忆](skills/tester-android/references/memory.md)。第二条只使用临时测试数据。

```powershell
.venv/Scripts/python.exe -m agent_service.handoff show --project-id tester --package com.gamestar.perfectpiano --run 20261227-2245
.venv/Scripts/python.exe -m unittest discover -s evaluations -v
```

策略改动另用 [独立题面](evaluations/cases.md) 评估，回答后再对照 [评分依据](evaluations/rubric.md)。交接工具测试不能替代模型行为评估。

每个应用使用独立目录 `projects/<package_name>/`。当前 CLI 生成单轮 `exploration.json` 和 `FEATURE_MAP.md`。下一阶段将由项目级 `FEATURE_MAP.json` 生成审阅版 Markdown，支持跨轮续探，见 [PRD §3.0](PRD.md#30-项目功能地图)。

## 本地探索器（当前首个真机切片）

Platform Tools 已安装到 `tools/platform-tools`。以下示例使用项目虚拟环境。

以下旧 CLI 只适用于已核实所有候选点击都安全的隔离测试环境。它会自行尝试入口，不能充当 Skill 的单步风险校验器。默认写入包名目录，会重写同名文件。每轮用 `--output` 指定新目录。CLI 尚未读取 `project.yaml` 的探索预算，省略 `--steps` 时默认尝试 12 次点击。`--depth` 达到 2 时记录子入口，暂不递归操作。

```powershell
$run = "projects/com.gamestar.perfectpiano/runs/$([guid]::NewGuid())"
.venv/Scripts/python.exe -m agent_service.cli explore --package com.gamestar.perfectpiano --serial 911ad916 --adb tools/platform-tools/adb.exe --steps 0 --output $run
```

示例只启动并观察首页，点击预算为零。本轮探索记录位于 `$run/exploration.json`，截图和 UI dump 位于 `$run/artifacts/`。旧版 `accept` 会原地修改文件，省略 ID 会批量标记。仅在人工核对后对副本指定已确认 ID，不能据此直接签发正式结论。

## 启动

```bash
python3 -m agent_service.cli serve
```

默认地址：`http://127.0.0.1:8787`。

## 当前接口

```bash
curl http://127.0.0.1:8787/health
curl -X POST http://127.0.0.1:8787/api/projects/tester/runs -H 'Content-Type: application/json' -d '{"target":{"platform":"android","package_name":"com.example.app","device_serial":"可选设备序列号"},"goal":"探索指定模块","mode":"exploration","risk_level":"safe"}'
curl http://127.0.0.1:8787/api/runs/<run_id>
curl http://127.0.0.1:8787/api/runs/<run_id>/events
```

上述示例用于创建和查询运行记录。创建时至少提供目标应用包名。HTTP 的 `resume` 只更新运行状态并记录事件，跨轮续探仍待实现。下一阶段验收见 [PRD §3.0](PRD.md#30-项目功能地图)，完整 MVP 验收见 PRD 第 11 节。
