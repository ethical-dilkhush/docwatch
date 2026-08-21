from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docwatch.models import DriftEntry, DriftLevel, DocumentEvent, EventKind
from docwatch.scanner import DocScanner


def _write(path: Path, content: str = "doc") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def test_scan_returns_created_and_ok(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "a.md")
    scanner = DocScanner(
        roots=[docs],
        warn_after=timedelta(seconds=1),
        stale_after=timedelta(seconds=5),
        delete_after=timedelta(seconds=300),
    )
    events, drift = scanner.scan()
    assert any(event.kind == EventKind.CREATED for event in events)
    assert drift[0].level == DriftLevel.OK
    assert drift[0].stale_reason is None


def test_scan_marks_warn_and_stale(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    target = docs / "old.md"
    _write(target)
    past = datetime.now() - timedelta(days=20)
    os.utime(target, (past.timestamp(), past.timestamp()))

    scanner = DocScanner(
        roots=[docs],
        warn_after=timedelta(seconds=10),
        stale_after=timedelta(days=15),
        delete_after=timedelta(days=30),
    )
    events, drift = scanner.scan()
    assert drift[0].level == DriftLevel.STALE
    assert drift[0].stale_reason is not None


def test_scan_detects_deletion(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    target = docs / "missing.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    _write(target)
    past = datetime.now() - timedelta(days=10)
    os.utime(target, (past.timestamp(), past.timestamp()))

    scanner = DocScanner(
        roots=[docs],
        warn_after=timedelta(seconds=1),
        stale_after=timedelta(seconds=5),
        delete_after=timedelta(days=5),
    )
    scanner.scan()

    target.unlink()
    events, drift = scanner.scan()
    assert any(event.kind == EventKind.DELETED for event in events)
    assert drift[0].level == DriftLevel.STALE
    assert drift[0].last_event.kind == EventKind.DELETED


def test_scan_skips_unknown_extensions(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    _write(docs / "script.js")
    scanner = DocScanner(
        roots=[docs],
        warn_after=timedelta(seconds=1),
        stale_after=timedelta(seconds=5),
        delete_after=timedelta(seconds=300),
    )
    events, drift = scanner.scan()
    assert not events
    assert not drift


def test_scan_ignores_nonexistent_root(tmp_path: Path) -> None:
    scanner = DocScanner(
        roots=[tmp_path / "missing"],
        warn_after=timedelta(seconds=1),
        stale_after=timedelta(seconds=5),
        delete_after=timedelta(seconds=300),
    )
    events, drift = scanner.scan()
    assert not events
    assert not drift
