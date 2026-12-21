"""Localized teaching strings, separate from English implementation and instructions."""
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name("locales.json").read_text(encoding="utf-8"))
