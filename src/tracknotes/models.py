"""Core data model shared by the parsers, the database and the UI."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

CATEGORIES = ("blocked", "overgrown", "private", "dangerous", "other")

CATEGORY_COLORS = {
    "blocked": "#d81b1b",
    "overgrown": "#2e7d32",
    "private": "#6a1b9a",
    "dangerous": "#ef6c00",
    "other": "#546e7a",
}


@dataclass
class TrackPoint:
    lat: float
    lon: float
    time: datetime | None = None
    ele: float | None = None


@dataclass
class PressPoint:
    """A manual lap-button press extracted from an activity file."""

    lat: float
    lon: float
    time: datetime
    index: int  # 1-based press number within the activity


@dataclass
class Annotation:
    category: str
    comment: str = ""


@dataclass
class Activity:
    name: str
    source_path: Path
    points: list[TrackPoint] = field(default_factory=list)
    presses: list[PressPoint] = field(default_factory=list)


def nearest_point(points: list[TrackPoint], time: datetime) -> TrackPoint | None:
    """The track point whose timestamp is closest to *time* (ignores untimed points)."""
    timed = [p for p in points if p.time is not None]
    if not timed:
        return None
    return min(timed, key=lambda p: abs((p.time - time).total_seconds()))
