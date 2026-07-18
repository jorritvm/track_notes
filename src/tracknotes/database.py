"""The notes database: a plain GPX 1.1 file of waypoints, readable by any GPX tool."""

from __future__ import annotations

from datetime import timezone
from pathlib import Path

import gpxpy
import gpxpy.gpx
from gpxpy.geo import haversine_distance

from tracknotes.models import Annotation, PressPoint

# A press matches an existing waypoint when timestamps agree (same press seen again,
# e.g. re-importing the FIT after the TCX) or when it sits on the same spot.
DEDUP_SECONDS = 5.0
DEDUP_METERS = 5.0

_CATEGORY_SYMBOLS = {
    "blocked": "Trail Head",
    "overgrown": "Forest",
    "private": "Restricted Area",
    "dangerous": "Danger Area",
    "other": "Flag",
}


class NotesDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)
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
            name=f"{annotation.category} {press.time:%Y-%m-%d}",
            description=annotation.comment or None,
            type=annotation.category,
            symbol=_CATEGORY_SYMBOLS.get(annotation.category, "Flag"),
        )
        self.gpx.waypoints.append(wpt)
        self.save()
        return wpt

    def save(self) -> None:
        self.path.write_text(self.gpx.to_xml(), encoding="utf-8")
