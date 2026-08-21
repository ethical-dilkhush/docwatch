from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docwatch.cli import main


def test_main_returns_zero_when_no_drift(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "fresh.md").write_text("hello")
    rc = main([str(docs)])
    assert rc == 0


def test_main_fails_on_stale_with_fail_on(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    target = docs / "stale.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("old")
    import os
    past = __import__("datetime").datetime.now() - __import__("datetime").timedelta(days=40)
    os.utime(target, (past.timestamp(), past.timestamp()))
    rc = main([str(docs), "--fail-on", "stale", "--warn-after", "1", "--stale-after", "1"])
    assert rc == 1


def test_main_returns_zero_on_ok_with_fail_on(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "ok.md").write_text("fresh")
    rc = main([str(docs), "--fail-on", "stale"])
    assert rc == 0


def test_main_writes_json_output(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "a.md").write_text("x")
    out = tmp_path / "report.json"
    rc = main([str(docs), "--format", "json", "--output", str(out)])
    assert rc == 0
    assert out.exists()
    assert '"path"' in out.read_text()
