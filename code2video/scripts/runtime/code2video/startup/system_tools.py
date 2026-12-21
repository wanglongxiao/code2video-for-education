"""Host-neutral binary and package discovery shared with the spatial renderer."""
import json
import os
from pathlib import Path
import shutil
import tempfile


def spatial_tools():
    dependencies = Path(os.environ.get("CODE2VIDEO_NODE_MODULES",
        str(Path(tempfile.gettempdir()) / "code2video-spatial-deps/node_modules"))).expanduser()
    candidates = [os.environ.get("CODE2VIDEO_CHROME"), shutil.which("chromium"),
                  shutil.which("chromium-browser"), shutil.which("google-chrome"),
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Chromium.app/Contents/MacOS/Chromium",
                  str(Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) /
                      "Google/Chrome/Application/chrome.exe")]
    browser = next((p for p in candidates if p and Path(p).is_file() and os.access(p, os.X_OK)), None)
    versions = {}
    for name, expected in (("three", "0.170.0"), ("puppeteer-core", "23.11.1")):
        try:
            versions[name] = json.loads((dependencies / name / "package.json").read_text())["version"] == expected
        except (OSError, KeyError, ValueError):
            versions[name] = False
    return shutil.which("node"), browser, dependencies.resolve(), versions
