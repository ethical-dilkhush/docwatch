from __future__ import annotations

import json
from datetime import timedelta
from io import StringIO
from typing import TextIO

from .models import DriftEntry, DriftLevel, DocumentEvent, EventKind


def _format_age(seconds: float) -> str:
    return str(timedelta(seconds=int(seconds)))


def render_drift_text(entries: list[DriftEntry], current: set[Path]) -> str:
    buffer = StringIO()
    if not entries:
        buffer.write("No drift detected.\n")
        return buffer.getvalue()

    buffer.write(f"{'PATH':<40} {'LEVEL':<8} {'AGE':<12} {'SIZE':>8}  DETAIL\n")
    buffer.write("-" * 90 + "\n")
    for entry in entries:
        path = str(entry.path)
        size = f"{(entry.last_event.size if entry.last_event.size is not None else 0):>8}"
        age = _format_age(entry.age_seconds)
        detail = entry.stale_reason or ""
        buffer.write(f"{path:<40} {entry.level.value:<8} {age:<12} {size}  {detail}\n")
    return buffer.getvalue()


def render_drift_json(entries: list[DriftEntry]) -> str:
    payload = []
    for entry in entries:
        payload.append(
            {
                "path": str(entry.path),
                "level": entry.level.value,
                "age_seconds": round(entry.age_seconds, 2),
                "last_event_kind": entry.last_event.kind.value,
                "last_event_at": entry.last_event.at.isoformat(),
                "size": entry.last_event.size,
                "reason": entry.stale_reason,
            }
        )
    return json.dumps(payload, indent=2)


def render_events_text(events: list[DocumentEvent]) -> str:
    buffer = StringIO()
    if not events:
        buffer.write("No events detected.\n")
        return buffer.getvalue()

    buffer.write(f"{'EVENT':<10} {'PATH':<40} {'AT':<25} SIZE\n")
    buffer.write("-" * 80 + "\n")
    for event in events:
        size = str(event.size) if event.size is not None else "n/a"
        buffer.write(
            f"{event.kind.value:<10} {str(event.path):<40} {event.at.isoformat():<25} {size}\n"
        )
    return buffer.getvalue()


def write_report(entries: list[DriftEntry], output: str | None) -> str | None:
    if not entries:
        return None
    if output is None:
        return render_drift_json(entries)
    lowered = output.lower()
    if lowered.endswith(".json"):
        return render_drift_json(entries)
    return render_drift_text(entries, current={entry.path for entry in entries})


def summary_line(entries: list[DriftEntry]) -> str:
    if not entries:
        return "docwatch: no drift detected"
    counts = {level: 0 for level in DriftLevel}
    for entry in entries:
        counts[entry.level] = counts.get(entry.level, 0) + 1
    return (
        "docwatch: "
        + ", ".join(f"{k.value}={counts[k]}" for k in DriftLevel)
        + " drift detected"
    )
