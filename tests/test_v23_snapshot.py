from pathlib import Path
import pytest


def test_frozen_imports_and_digest(tmp_path):
    from scripts.v23_freeze import freeze, verify
    dest = tmp_path / "copy"
    m = freeze(Path.cwd(), dest, "test")
    assert len(m["inputs"]) == 12 and not (dest / ".env").exists()
    assert verify(dest) == m
    with pytest.raises(FileExistsError):
        freeze(Path.cwd(), dest, "test")
    (dest / "src/workflow/graph.py").write_bytes(b"changed")
    with pytest.raises(ValueError):
        verify(dest)
