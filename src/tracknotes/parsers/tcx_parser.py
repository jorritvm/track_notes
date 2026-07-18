"""TCX parsing via stdlib ElementTree.

Every ``<Lap>`` after the first one starts at a lap-button press: its ``StartTime``
is the press timestamp and its first positioned trackpoint is the press location.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from tracknotes.models import Activity, PressPoint, TrackPoint

NS = {"t": "http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"}


def _parse_trackpoint(tp: ET.Element) -> TrackPoint | None:
    pos = tp.find("t:Position", NS)
    if pos is None:
        return None
    lat = pos.findtext("t:LatitudeDegrees", namespaces=NS)
    lon = pos.findtext("t:LongitudeDegrees", namespaces=NS)
    if lat is None or lon is None:
        return None
    time_text = tp.findtext("t:Time", namespaces=NS)
    ele_text = tp.findtext("t:AltitudeMeters", namespaces=NS)
    return TrackPoint(
        lat=float(lat),
        lon=float(lon),
        time=datetime.fromisoformat(time_text) if time_text else None,
        ele=float(ele_text) if ele_text else None,
    )


def parse_tcx(path: Path) -> Activity:
    root = ET.parse(path).getroot()
    activity_el = root.find(".//t:Activities/t:Activity", NS)
    if activity_el is None:
        raise ValueError(f"No <Activity> found in {path}")

    points: list[TrackPoint] = []
    presses: list[PressPoint] = []

    laps = activity_el.findall("t:Lap", NS)
    laps.sort(key=lambda lap: lap.get("StartTime") or "")
    for lap_no, lap in enumerate(laps):
        lap_points = [
            pt
            for tp in lap.findall("t:Track/t:Trackpoint", NS)
            if (pt := _parse_trackpoint(tp)) is not None
        ]
        if lap_no > 0 and lap_points:
            start_text = lap.get("StartTime")
            press_time = datetime.fromisoformat(start_text) if start_text else lap_points[0].time
            if press_time is not None:
                presses.append(
                    PressPoint(
                        lat=lap_points[0].lat,
                        lon=lap_points[0].lon,
                        time=press_time,
                        index=len(presses) + 1,
                    )
                )
        points.extend(lap_points)

    return Activity(name=path.stem, source_path=path, points=points, presses=presses)
