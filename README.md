# Tester 应用事实与可执行测试知识平台

Tester 通过 ADB、UIAutomator 和模型，在边界、覆盖率和停止条件约束下自主探索运行时指定的 Android 应用，沉淀页面、UI 元素、定位器、业务动作、事实、正式预期、断言和证据。平台不绑定某个固定应用。

核心主链是：真实设备观察 → 页面事实/Page Object → `model_expected` → 文档或人工确认的 `accepted_expected` → 确定性断言 → 结果与证据报告。

当前处于阶段 1，设备观察与受约束单轮探索。CLI 可操作一级入口并识别子入口。HTTP 服务可保存运行、观察、知识、预期与断言记录，尚未接通自动设备执行和正式预期绑定校验。

每个应用使用独立目录 `projects/<package_name>/`。当前 CLI 生成单轮 `exploration.json` 和 `FEATURE_MAP.md`。下一阶段将由项目级 `FEATURE_MAP.json` 生成审阅版 Markdown，支持跨轮续探，见 [PRD §3.0](PRD.md#30-项目功能地图)。

## 本地探索器（当前首个真机切片）

Platform Tools 已安装到 `tools/platform-tools`。以下示例使用项目虚拟环境。

当前探索器默认写入包名目录，会重写同名文件。请像下例一样每轮用 `--output` 指定新目录。CLI 尚未读取 `project.yaml` 的探索预算，省略 `--steps` 时默认尝试 12 次点击。`--depth` 达到 2 时记录子入口，暂不递归操作。

```powershell
$run = "projects/com.gamestar.perfectpiano/runs/$([guid]::NewGuid())"
.venv/Scripts/python.exe -m agent_service.cli explore --package com.gamestar.perfectpiano --serial 911ad916 --adb tools/platform-tools/adb.exe --steps 3 --output $run
```

本轮探索记录位于 `$run/exploration.json`，截图和 UI dump 位于 `$run/artifacts/`。当前 `accept` 会原地修改文件。仅在人工逐条核对后，对副本指定已确认的候选 ID。

```powershell
Copy-Item -LiteralPath "$run/exploration.json" -Destination "$run/review.json"
.venv/Scripts/python.exe -m agent_service.cli accept "$run/review.json" --ids model_expected_001
```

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
