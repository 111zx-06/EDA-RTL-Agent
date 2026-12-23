"""Content-addressed disk cache for synthesis and verification results."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class ResultCache:
    """Simple atomic JSON cache keyed by (namespace, content_hash, extra_key)."""

    def __init__(self, cache_dir: Path, enabled: bool = True) -> None:
        self.cache_dir = cache_dir
        self.enabled = enabled
        if self.enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_path(self, namespace: str, key_parts: list[str]) -> Path:
        raw = "|".join(key_parts).encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        ns_dir = self.cache_dir / namespace
        ns_dir.mkdir(parents=True, exist_ok=True)
        return ns_dir / f"{digest}.json"

    def get(self, namespace: str, key_parts: list[str]) -> dict[str, Any] | None:
        if not self.enabled:
            return None
        path = self._key_path(namespace, key_parts)
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def set(self, namespace: str, key_parts: list[str], payload: dict[str, Any]) -> None:
        if not self.enabled:
            return
        path = self._key_path(namespace, key_parts)
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            tmp.replace(path)
        except OSError:
            pass
