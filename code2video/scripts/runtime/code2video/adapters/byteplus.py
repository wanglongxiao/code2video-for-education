"""Optional bridge to the original project, imported only when selected."""
from pathlib import Path

from ..runtime import Command, digest


class BytePlusAdapter:
    def __init__(self, settings):
        from code2eduvideo.commands import CommandService as LegacyService
        from code2eduvideo.config import load_settings as legacy_settings
        self.settings = legacy_settings(root=settings.root, mode=settings.mode, overrides=settings.values)
        self.inner = LegacyService(self.settings)
        self.run_id = self.inner.run_id

    @property
    def jobs(self):
        return self.inner.jobs

    def __enter__(self):
        self.inner.__enter__()
        return self

    def __exit__(self, *args):
        return self.inner.__exit__(*args)

    def execute(self, command):
        command = Command.model_validate(command)
        payload = command.model_dump()
        if command.asset:
            path = Path(command.asset)
            path = path if path.is_absolute() else self.settings.root / path
            if not path.resolve().is_relative_to(self.settings.root):
                staged = self.settings.local / "portable-inputs" / (digest(path) + path.suffix)
                staged.parent.mkdir(parents=True, exist_ok=True)
                staged.write_bytes(path.read_bytes())
                payload["asset"] = str(staged.relative_to(self.settings.root))
        return self.inner.execute(payload)
