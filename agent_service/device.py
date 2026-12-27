"""ADB device adapter. Business code talks to this interface, never to adb directly."""
from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Observation:
    serial: str
    package: str
    activity: str
    ui_xml: str
    screenshot: str | None


class AdbDevice:
    def __init__(self, serial: str | None = None, adb: str = "adb", artifact_dir: str = "artifacts"):
        self.serial, self.adb = serial, adb
        self.artifact_dir = Path(artifact_dir)
        self.artifact_dir.mkdir(parents=True, exist_ok=True)

    def _run(self, *args: str, binary: bool = False):
        cmd = [self.adb] + (["-s", self.serial] if self.serial else []) + list(args)
        if binary:
            return subprocess.run(cmd, check=True, capture_output=True).stdout
        return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

    def shell(self, *args: str) -> str:
        return self._run("shell", *args)

    def launch(self, package: str):
        self.shell("monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1")
        # Some apps expose a Splash activity for several seconds.  Do not
        # snapshot that transient surface as the project's initial page.
        deadline = time.time() + 12
        while time.time() < deadline:
            try:
                self.shell("uiautomator", "dump", "/sdcard/window.xml")
                ui = self.shell("cat", "/sdcard/window.xml") or ""
                windows = self.shell("dumpsys", "window", "windows")
                focus = next((line.strip() for line in windows.splitlines() if "mCurrentFocus" in line), "")
                is_splash = ".Splash" in focus or "Splash" in focus
                has_nodes = "<node" in ui and "bounds=\"[" in ui
                still_splash_layout = "splash_container" in ui or "id/app_logo" in ui
                if not is_splash and has_nodes and not still_splash_layout:
                    return
            except subprocess.CalledProcessError:
                pass
            time.sleep(.35)
        # Keep the final observation useful even when the app is slow or
        # blocked: observe() will preserve the actual evidence and activity.

    def observe(self, package: str, label: str) -> Observation:
        self.shell("uiautomator", "dump", "/sdcard/window.xml")
        ui = self.shell("cat", "/sdcard/window.xml") or "<hierarchy/>"
        activity = self.shell("dumpsys", "window", "windows")
        focus = next((line.strip() for line in activity.splitlines() if "mCurrentFocus" in line), "")
        shot = self.artifact_dir / f"{label}.png"
        shot.write_bytes(self._run("exec-out", "screencap", "-p", binary=True))
        xml_path = self.artifact_dir / f"{label}.xml"
        xml_path.write_text(ui, encoding="utf-8")
        return Observation(self.serial or "default", package, focus, ui, str(shot))

    def tap(self, bounds: tuple[int, int, int, int]):
        x1, y1, x2, y2 = bounds
        try:
            self.shell("input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
        except subprocess.CalledProcessError:
            return False
        time.sleep(.7)
        return True

    def back(self):
        try:
            self.shell("input", "keyevent", "4")
        except subprocess.CalledProcessError:
            return False
        time.sleep(.5)
        return True

