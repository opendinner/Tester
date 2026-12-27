"""Small, auditable exploration loop and knowledge package writer."""
from __future__ import annotations
import json, re, uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from .device import AdbDevice, Observation

SAFE_CLASSES = {"android.widget.Button", "android.widget.ImageButton", "android.widget.TextView", "android.widget.ImageView", "android.view.View"}

def parse_nodes(xml: str):
    root = ET.fromstring(xml)
    out = []
    for n in root.iter("node"):
        a = n.attrib
        if a.get("clickable") != "true" or a.get("class") not in SAFE_CLASSES:
            continue
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", a.get("bounds", ""))
        if not m: continue
        out.append({"text": a.get("text", ""), "content_desc": a.get("content-desc", ""), "resource_id": a.get("resource-id", ""), "class": a.get("class"), "bounds": [int(x) for x in m.groups()]})
    return out

def semantic_name(node, index):
    return node["content_desc"] or node["text"] or (("图标功能" if "Image" in node["class"] else "操作入口") + f" {index + 1}")

def locator(node):
    if node["resource_id"]: return {"strategy": "resource_id", "value": node["resource_id"]}
    if node["content_desc"]: return {"strategy": "content_desc", "value": node["content_desc"]}
    if node["text"]: return {"strategy": "text", "value": node["text"]}
    return {"strategy": "bounds", "value": node["bounds"]}

class Explorer:
    def __init__(self, device: AdbDevice, package: str, out_dir="knowledge"):
        self.device, self.package = device, package
        self.out = Path(out_dir); self.out.mkdir(parents=True, exist_ok=True)
        self.data = {"schema": "tester.knowledge.v2", "project_id": "tester", "package": package, "screens": [], "observations": [], "expectations": [], "business_actions": [], "transitions": []}

    def _screen(self, obs: Observation, nodes):
        fingerprint = str(hash(tuple((n["resource_id"], n["content_desc"], n["text"]) for n in nodes)))
        screen = {"screen_id": "screen_" + fingerprint[-10:], "name": self._screen_name(obs, nodes), "activity": obs.activity, "package": obs.package, "state": "observed", "evidence": [obs.screenshot], "elements": []}
        for n in nodes:
            screen["elements"].append({"element_id": "element_" + uuid.uuid4().hex[:8], "semantic": semantic_name(n, len(screen["elements"])), "locator": locator(n), "ui": n, "state": "observed", "evidence": [obs.screenshot]})
        return screen

    def _screen_name(self, obs, nodes):
        labels = [n["content_desc"] or n["text"] for n in nodes if n["content_desc"] or n["text"]]
        return ("、".join(labels[:3]) + "页面") if labels else (obs.activity.rsplit("/",1)[-1] + "页面")

    def run(self, max_steps=3, max_depth=2):
        self.data["exploration"] = {
            "selection_policy": "先建立页面语义功能树，再对每个一级功能独立重置并深度优先",
            "stop_boundary_rule": "新页面签名和新可交互元素均不再出现，或达到动作/深度上限",
            "max_steps": max_steps, "max_depth": max_depth,
        }
        self.device.launch(self.package)
        before = self.device.observe(self.package, "step_000_before")
        nodes = parse_nodes(before.ui_xml)
        screen = self._screen(before, nodes); self.data["screens"].append(screen)
        roots = [{"name": semantic_name(n, i), "depth": 1, "locator": locator(n), "children": []} for i, n in enumerate(nodes)]
        self.data["feature_tree"] = roots
        budget = max_steps
        for i, root in enumerate(roots):
            if budget <= 0: break
            self.device.launch(self.package)
            base = self.device.observe(self.package, f"module_{i:03d}_before")
            match = next((n for n in parse_nodes(base.ui_xml) if locator(n) == root["locator"]), None)
            if not match: root["stop_reason"] = "入口不可定位"; continue
            executed = self.device.tap(tuple(match["bounds"])); budget -= 1
            after = self.device.observe(self.package, f"module_{i:03d}_after")
            after_nodes = parse_nodes(after.ui_xml)
            child_screen = self._screen(after, after_nodes)
            if child_screen["screen_id"] not in [x["screen_id"] for x in self.data["screens"]]: self.data["screens"].append(child_screen)
            aid = f"action_{i+1:03d}"
            root["action_id"] = aid
            root["children"] = [{"name": semantic_name(n, j), "depth": 2, "locator": locator(n), "children": []} for j, n in enumerate(after_nodes)] if max_depth >= 2 else []
            changed = before.ui_xml != after.ui_xml
            self.data["business_actions"].append({
                "action_id": aid, "name": root["name"], "intent": f"使用应用中的{root['name']}功能",
                "status": "inferred", "confidence": 0.5,
                "preconditions": [{"type": "package_launched", "package": self.package}, {"type": "screen", "screen_id": screen["screen_id"]}],
                "ui_mapping": {"screen_id": screen["screen_id"], "locator": root["locator"], "steps": [{"step": 1, "type": "tap", "target": root["locator"], "target_semantic": root["name"], "verification": {"screen_id": child_screen["screen_id"], "state_changed": changed}}]},
                "outcome": {"observed": "页面状态发生变化" if changed else "页面未观察到可见变化", "screen_id": child_screen["screen_id"], "evidence": [base.screenshot, after.screenshot]},
                "failure_paths": [{"condition": "目标控件不可定位", "handling": "停止并重新观察当前页面"}],
                "replay": {"deterministic": bool(root["locator"].get("strategy") != "bounds"), "requires_reobservation": True},
            })
            self.data["expectations"].append({"expectation_id": "model_expected_" + aid[7:], "status": "candidate", "type": "state_change", "action_id": aid, "expected": "进入该功能对应状态" if changed else "功能入口未导致可见状态变化", "executed": executed, "evidence": [base.screenshot, after.screenshot]})
            self.data["transitions"].append({"from": screen["screen_id"], "to": child_screen["screen_id"], "action_id": aid, "feature": root["name"], "observed_change": changed, "evidence": [base.screenshot, after.screenshot]})
            root["stop_reason"] = "子入口已识别，等待下一轮深度探索" if root["children"] else "没有新的可交互元素"
            write_outline(self.data, self.out / "FEATURE_MAP.md")
        self.data["exploration"]["stop_reason"] = "一级功能遍历完成" if budget > 0 else "达到动作预算边界"
        path = self.out / "exploration.json"; path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        write_outline(self.data, self.out / "FEATURE_MAP.md"); write_knowledge_package(self.data, self.out)
        return path

def write_knowledge_package(data, out):
    """Write stable, reviewable views for business, UI graph and expectations."""
    business = {"schema": "tester.business_logic.v1", "package": data.get("package"), "actions": data.get("business_actions", []), "modules": data.get("feature_modules", [])}
    ui = {"schema": "tester.ui_graph.v1", "package": data.get("package"), "screens": data.get("screens", []), "transitions": data.get("transitions", [])}
    expectations = {"schema": "tester.operation_expectations.v1", "package": data.get("package"), "items": data.get("expectations", []), "confirmation_rule": "candidate 只能在人工或文档确认后变为 accepted_expected"}
    memory = {"schema": "tester.ai_memory.v1", "package": data.get("package"), "purpose": "给 Agent 复用已观察过的业务操作", "usage": "先匹配 intent 和 preconditions，再按 ui_mapping.steps 逐步执行，并用 outcome.verification_signals 验证", "actions": data.get("business_actions", []), "pages": [{"screen_id": s.get("screen_id"), "name": s.get("name"), "activity": s.get("activity"), "elements": [{"semantic": e.get("semantic"), "locator": e.get("locator")} for e in s.get("elements", [])]} for s in data.get("screens", [])], "limitations": ["业务名称和语义可能仍需人工确认", "未验证的动作不得视为稳定流程"]}
    for name, payload in (("business_logic.json", business), ("ai_memory.json", memory), ("ui_graph.json", ui), ("operation_expectations.json", expectations)):
        (Path(out) / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

def write_outline(data, path):
    lines = [f"# 功能大纲：{data.get('package', 'unknown')}", "", "> 该文档由设备观察和受控探索持续补充。功能名称是当前模型判断，需结合证据确认。", "", "## 项目概览", "", f"- 包名：`{data.get('package', '')}`", f"- Schema：`{data.get('schema', '')}`", "- 探索状态：持续补充", ""]
    screens = data.get("screens", [])
    if screens:
        lines += ["## 页面与一级功能", ""]
    for screen in screens:
        lines += [f"### {screen.get('name', screen['screen_id'])}（`{screen['screen_id']}`）", "", f"- Activity：`{screen.get('activity', '')}`", f"- 状态：{screen.get('state', 'observed')}", f"- 证据：{', '.join('`'+str(x)+'`' for x in screen.get('evidence', []))}", "", "#### 一级功能节点", ""]
        for i, element in enumerate(screen.get("elements", []), 1):
            name = element.get("semantic", "未命名功能")
            loc = element.get("locator", {})
            related = [a for a in data.get("business_actions", []) if a.get("ui_mapping", {}).get("screen_id") == screen["screen_id"] and a.get("ui_mapping", {}).get("locator") == loc]
            status = "已探索" if related else "待探索"
            lines += [f"{i}. **{name}**（{status}）", f"   - 定位器：`{loc.get('strategy')}` = `{loc.get('value')}`", f"   - 元素证据：{', '.join('`'+str(x)+'`' for x in element.get('evidence', []))}"]
            for action in related:
                lines.append(f"   - 动作：`{action.get('action_id')}`，映射步骤 `{action.get('ui_mapping', {}).get('steps', [{}])[0].get('type', 'tap')}`")
            lines.append("   - 子模块：探索后追加")
        lines.append("")
    lines += ["## 探索记录", "", f"- 选择策略：{data.get('exploration', {}).get('selection_policy', '未设置')}", f"- 停止边界：{data.get('exploration', {}).get('stop_boundary_rule', '未设置')}", f"- 当前停止原因：{data.get('exploration', {}).get('stop_reason', '尚未停止')}", ""]
    for t in data.get("transitions", []):
        lines.append(f"- `{t['action_id']}`：`{t['from']}` → `{t['to']}`，状态变化：`{t.get('observed_change')}`")
    lines += ["", "## 待确认项", "", "- 一级功能的业务名称和边界需要人工确认。", "- `model_expected` 只有在人工或文档确认后才能成为正式预期。"]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path

def accept(path: str, ids: list[str] | None = None):
    p = Path(path); d = json.loads(p.read_text(encoding="utf-8")); ids = set(ids or [x["expectation_id"] for x in d["expectations"]])
    for e in d["expectations"]:
        if e["expectation_id"] in ids: e.update(status="accepted", accepted_source="manual_correction")
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8"); return p

