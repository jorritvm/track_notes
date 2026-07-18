"""FIT parsing via fitdecode.

The track comes from ``record`` messages. Button presses are ``lap`` messages with
``lap_trigger == 'manual'``; the closing lap of a session is triggered by
``session_end`` instead, so it is excluded automatically.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import fitdecode

from tracknotes.models import Activity, PressPoint, TrackPoint, nearest_point

# Garmin stores positions as 32-bit semicircles.
SEMICIRCLE_TO_DEG = 180 / 2**31


def parse_fit(path: Path) -> Activity:
    points: list[TrackPoint] = []
    laps: list[dict] = []

    with fitdecode.FitReader(path) as reader:
        for frame in reader:
            if not isinstance(frame, fitdecode.FitDataMessage):
                continue
            if frame.name == "record":
                lat = frame.get_value("position_lat", fallback=None)
                lon = frame.get_value("position_long", fallback=None)
                if lat is None or lon is None:
                    continue
                ele = frame.get_value("enhanced_altitude", fallback=None)
                if ele is None:
                    ele = frame.get_value("altitude", fallback=None)
                points.append(
                    TrackPoint(
                        lat=lat * SEMICIRCLE_TO_DEG,
                        lon=lon * SEMICIRCLE_TO_DEG,
                        time=frame.get_value("timestamp", fallback=None),
                        ele=ele,
                    )
                )
            elif frame.name == "lap":
                laps.append(
                    {
                        "start_time": frame.get_value("start_time", fallback=None),
                        "elapsed": frame.get_value("total_elapsed_time", fallback=None),
                        "end_lat": frame.get_value("end_position_lat", fallback=None),
                        "end_lon": frame.get_value("end_position_long", fallback=None),
                        "trigger": frame.get_value("lap_trigger", fallback=None),
                    }
                )

    laps.sort(key=lambda lap: lap["start_time"])

    presses: list[PressPoint] = []
    for i, lap in enumerate(laps):
        if lap["trigger"] != "manual":
            continue
        # The press ends this lap and starts the next; the next lap's start_time is
        # the most reliable press timestamp.
        if i + 1 < len(laps) and laps[i + 1]["start_time"] is not None:
            press_time = laps[i + 1]["start_time"]
        elif lap["start_time"] is not None and lap["elapsed"] is not None:
            press_time = lap["start_time"] + timedelta(seconds=lap["elapsed"])
        else:
            continue

        if lap["end_lat"] is not None and lap["end_lon"] is not None:
            lat = lap["end_lat"] * SEMICIRCLE_TO_DEG
            lon = lap["end_lon"] * SEMICIRCLE_TO_DEG
        else:
            near = nearest_point(points, press_time)
            if near is None:
                continue
            lat, lon = near.lat, near.lon

        presses.append(PressPoint(lat=lat, lon=lon, time=press_time, index=len(presses) + 1))

    return Activity(name=path.stem, source_path=path, points=points, presses=presses)
