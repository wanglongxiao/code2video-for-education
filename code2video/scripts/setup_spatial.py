"""Install pinned optional spatial renderer dependencies in an external cache."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile


def main():
    if not shutil.which("npm"):
        raise SystemExit("Install Node.js 20+ with npm, then rerun this setup.")
    destination = Path(os.environ.get(
        "CODE2VIDEO_NODE_MODULES",
        str(Path(tempfile.gettempdir()) / "code2video-spatial-deps/node_modules"))).expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    log = destination.parent / "install.log"
    with log.open("wb") as output:
        result = subprocess.run(
            ["npm", "install", "--prefix", str(destination.parent), "--no-audit",
             "--no-fund", "--ignore-scripts", "--save-exact",
             "three@0.170.0", "puppeteer-core@23.11.1"],
            stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"Dependency installation failed; inspect {log}")
    print(f"Installed local spatial dependencies: {destination}")
    print("Use installed Chromium, or set CODE2VIDEO_CHROME to its executable.")


if __name__ == "__main__":
    main()
