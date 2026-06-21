from __future__ import annotations

import json
from pathlib import Path


class PromptRegistry:
    def __init__(self, prompt_root: Path):
        self.prompt_root = prompt_root
        manifest_path = prompt_root / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(f"Prompt manifest not found: {manifest_path}")
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    def load(self, name: str) -> str:
        spec = self.manifest.get(name)
        if spec is None:
            raise KeyError(f"Unknown prompt: {name}")
        path = self.prompt_root / spec["path"]
        return path.read_text(encoding="utf-8")

    def version(self, name: str) -> str:
        spec = self.manifest.get(name)
        if spec is None:
            raise KeyError(f"Unknown prompt: {name}")
        return str(spec["version"])
