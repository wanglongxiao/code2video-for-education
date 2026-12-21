"""Standalone Skill entry point using the bundled portable runtime."""
from pathlib import Path
import sys

runtime = Path(__file__).resolve().parent / "runtime"
if runtime.is_dir():
    sys.path.insert(0, str(runtime))
from code2video.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
