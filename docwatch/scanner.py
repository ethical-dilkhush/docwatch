from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterator, Sequence, TextIO

from .models import DriftEntry, DriftLevel, DocumentEvent, EventKind


def _now() -> datetime:
    return datetime.now()


def _stat_path(path: Path) -> tuple[int, datetime]:
    st = os.stat(path)
    size = int(st.st_size)
    mtime = datetime.fromtimestamp(st.st_mtime)
    return size, mtime


def iter_candidate_files(roots: Sequence[str | Path]) -> Iterator[Path]:
    extensions = {".md", ".markdown", ".mdx", ".txt", ".rst", ".html"}
    for root in roots:
        r = Path(root)
        if not r.exists() or not r.is_dir():
            continue
        for dirpath, _, filenames in os.walk(r):
            for name in filenames:
                p = Path(dirpath) / name
                if p.suffix.lower() in extensions:
                    yield p


def _detect_deletions(
    current: set[Path],
    previous: set[Path],
    previous_mtimes: dict[Path, datetime],
    now: datetime,
    delete_after_seconds: float,
) -> list[DocumentEvent]:
    events: list[DocumentEvent] = []
    for path in previous - current:
        last_seen = previous_mtimes.get(path)
        if last_seen is None:
            continue
        if (now - last_seen).total_seconds() > delete_after_seconds:
            events.append(
                DocumentEvent(
                    path=path,
                    kind=EventKind.DELETED,
                    at=last_seen,
                )
            )
    return events


def _detect_modifications(
    current: set[Path],
    previous: set[Path],
    current_mtimes: dict[Path, datetime],
    previous_mtimes: dict[Path, datetime],
) -> list[DocumentEvent]:
    events: list[DocumentEvent] = []
    for path in current:
        mtime = current_mtimes.get(path)
        if mtime is None:
            continue
        if path not in previous or previous_mtimes.get(path) != mtime:
            size, _ = _stat_path(path)
            events.append(
                DocumentEvent(
                    path=path,
                    kind=EventKind.MODIFIED if path in previous else EventKind.CREATED,
                    at=mtime,
                    size=size,
                )
            )
    return events


def _build_current_snapshot(
    roots: Sequence[str | Path],
) -> tuple[set[Path], dict[Path, datetime]]:
    current: set[Path] = set()
    current_mtimes: dict[Path, datetime] = {}
    for path in iter_candidate_files(roots):
        current.add(path)
        _, mtime = _stat_path(path)
        current_mtimes[path] = mtime
    return current, current_mtimes


def discover_events(
    roots: Sequence[str | Path],
    previous: set[Path],
    previous_mtimes: dict[Path, datetime],
    delete_after_seconds: float,
) -> tuple[list[DocumentEvent], set[Path], dict[Path, datetime]]:
    now = _now()
    current, current_mtimes = _build_current_snapshot(roots)
    events: list[DocumentEvent] = []
    events.extend(
        _detect_deletions(current, previous, previous_mtimes, now, delete_after_seconds)
    )
    events.extend(
        _detect_modifications(current, previous, current_mtimes, previous_mtimes)
    )
    events.sort(key=lambda event: event.at, reverse=True)
    return events, current, current_mtimes


class DocScanner:
    def __init__(
        self,
        roots: Sequence[str | Path],
        warn_after: timedelta,
        stale_after: timedelta,
        delete_after: timedelta,
    ) -> None:
        self.roots = list(roots)
        self.warn_after = warn_after
        self.stale_after = stale_after
        self.delete_after = delete_after
        self._previous: set[Path] = set()
        self._previous_mtimes: dict[Path, datetime] = {}

    def scan(self) -> tuple[list[DocumentEvent], list[DriftEntry]]:
        events, current, current_mtimes = discover_events(
            self.roots,
            self._previous,
            self._previous_mtimes,
            self.delete_after.total_seconds(),
        )
        self._previous = current
        self._previous_mtimes = current_mtimes

        drift: list[DriftEntry] = []
        stale_reasons = {
            event.path: f"deleted after {event.at.isoformat()}"
            for event in events
            if event.kind == EventKind.DELETED
        }

        for path in current:
            mtime = current_mtimes.get(path)
            if mtime is None:
                continue
            age = (_now() - mtime).total_seconds()
            if age < self.warn_after.total_seconds():
                level = DriftLevel.OK
                reason = None
            elif age < self.stale_after.total_seconds():
                level = DriftLevel.WARN
                reason = f"last modified {timedelta(seconds=int(age))} ago"
            else:
                level = DriftLevel.STALE
                reason = f"last modified {timedelta(seconds=int(age))} ago"
            size, _ = _stat_path(path)
            drift.append(
                DriftEntry(
                    path=path,
                    last_event=DocumentEvent(
                        path=path,
                        kind=EventKind.MODIFIED,
                        at=mtime,
                        size=size,
                    ),
                    age_seconds=age,
                    level=level,
                    stale_reason=reason,
                )
            )

        for event in events:
            if event.kind != EventKind.DELETED:
                continue
            drift.append(
                DriftEntry(
                    path=event.path,
                    last_event=event,
                    age_seconds=(_now() - event.at).total_seconds(),
                    level=DriftLevel.STALE,
                    stale_reason=stale_reasons.get(event.path, "missing"),
                )
            )

        drift.sort(key=lambda item: item.age_seconds, reverse=True)
        return events, drift
