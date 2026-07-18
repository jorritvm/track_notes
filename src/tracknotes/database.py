"""The notes database: a plain GPX 1.1 file of waypoints, readable by any GPX tool."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path

import gpxpy
import gpxpy.gpx
from gpxpy.geo import haversine_distance

from tracknotes.models import CATEGORIES, Annotation, PressPoint

# A press matches an existing waypoint when timestamps agree (same press seen again,
# e.g. re-importing the FIT after the TCX) or when it sits on the same spot.
DEDUP_SECONDS = 5.0
DEDUP_METERS = 5.0

# Basecamp's colored-circle symbols (see data/NOGO.gpx) so the notes render
# as friendly colored dots when the database is opened in Basecamp.
_CATEGORY_SYMBOLS = {
    "blocked": "Circle, Red",
    "difficult": "Circle, Orange",
    "great": "Circle, Green",
    "other": "Circle, Blue",
}

_SYMBOL_CATEGORIES = {sym: cat for cat, sym in _CATEGORY_SYMBOLS.items()}


def waypoint_category(wpt: gpxpy.gpx.GPXWaypoint) -> str:
    """The note category of a waypoint, from its <type> or its circle symbol."""
    if wpt.type in CATEGORIES:
        return wpt.type
    return _SYMBOL_CATEGORIES.get(wpt.symbol or "", "other")


class NotesDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._backed_up = False
        if self.path.exists() and self.path.stat().st_size > 0:
            with open(self.path, encoding="utf-8") as fh:
                self.gpx = gpxpy.parse(fh)
        else:
            self.gpx = gpxpy.gpx.GPX()
            self.gpx.creator = "TrackNotes"
            self.gpx.name = "TrackNotes trail notes"

    @property
    def waypoints(self) -> list[gpxpy.gpx.GPXWaypoint]:
        return self.gpx.waypoints

    def find_match(self, press: PressPoint) -> gpxpy.gpx.GPXWaypoint | None:
        """An existing waypoint recording this same press, if any."""
        press_time = press.time
        if press_time.tzinfo is None:
            press_time = press_time.replace(tzinfo=timezone.utc)
        for wpt in self.gpx.waypoints:
            if wpt.time is not None:
                wpt_time = wpt.time if wpt.time.tzinfo else wpt.time.replace(tzinfo=timezone.utc)
                if abs((wpt_time - press_time).total_seconds()) <= DEDUP_SECONDS:
                    return wpt
            if haversine_distance(wpt.latitude, wpt.longitude, press.lat, press.lon) <= DEDUP_METERS:
                return wpt
        return None

    def add_note(self, press: PressPoint, annotation: Annotation) -> gpxpy.gpx.GPXWaypoint:
        wpt = gpxpy.gpx.GPXWaypoint(
            latitude=press.lat,
            longitude=press.lon,
            time=press.time,
            name=f"{press.time:%Y-%m-%d} {annotation.comment}".strip(),
            type=annotation.category,
            symbol=_CATEGORY_SYMBOLS.get(annotation.category, _CATEGORY_SYMBOLS["other"]),
        )
        self.gpx.waypoints.append(wpt)
        self.save()
        return wpt

    def save(self) -> None:
        self._backup_previous_version()
        self.path.write_text(self.gpx.to_xml(), encoding="utf-8")

    def _backup_previous_version(self) -> None:
        """Copy the file as it was before this session's first save, timestamped."""
        if self._backed_up or not self.path.exists():
            self._backed_up = True
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = self.path.with_name(f"{self.path.stem}.{stamp}{self.path.suffix}")
        shutil.copy2(self.path, backup)
        self._backed_up = True
