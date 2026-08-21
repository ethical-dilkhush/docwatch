from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path


class EventKind(str, Enum):
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    RENAMED = "renamed"


class DriftLevel(str, Enum):
    OK = "ok"
    WARN = "warn"
    STALE = "stale"


@dataclass
class DocumentEvent:
    path: Path
    kind: EventKind
    at: datetime
    size: int | None = None
    old_path: Path | None = None


@dataclass
class DriftEntry:
    path: Path
    last_event: DocumentEvent
    age_seconds: float
    level: DriftLevel
    stale_reason: str | None = None
