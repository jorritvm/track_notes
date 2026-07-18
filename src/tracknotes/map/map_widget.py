"""Leaflet map embedded in a QWebEngineView, driven over a QWebChannel bridge."""

from __future__ import annotations

import json
from pathlib import Path

from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView

from tracknotes.database import NotesDatabase
from tracknotes.models import CATEGORY_COLORS, Activity, PressPoint

_MAP_HTML = Path(__file__).resolve().parent / "map.html"


class _Bridge(QObject):
    jsReady = pyqtSignal()
    markerClicked = pyqtSignal(int)

    @pyqtSlot()
    def js_ready(self) -> None:
        self.jsReady.emit()

    @pyqtSlot(int)
    def marker_clicked(self, index: int) -> None:
        self.markerClicked.emit(index)


class MapWidget(QWebEngineView):
    markerClicked = pyqtSignal(int)  # press index (1-based)

    def __init__(self, parent=None):
        super().__init__(parent)
        # The page is loaded from file:// but needs OSM tiles from the network.
        self.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        self._ready = False
        self._pending: list[str] = []

        self._bridge = _Bridge(self)
        self._bridge.jsReady.connect(self._on_js_ready)
        self._bridge.markerClicked.connect(self.markerClicked)

        self._channel = QWebChannel(self)
        self._channel.registerObject("bridge", self._bridge)
        self.page().setWebChannel(self._channel)

        self.load(QUrl.fromLocalFile(str(_MAP_HTML)))

    # -- plumbing ---------------------------------------------------------

    def _on_js_ready(self) -> None:
        self._ready = True
        for code in self._pending:
            self.page().runJavaScript(code)
        self._pending.clear()

    def _js(self, code: str) -> None:
        if self._ready:
            self.page().runJavaScript(code)
        else:
            self._pending.append(code)

    # -- API used by the main window --------------------------------------

    def show_activity(self, activity: Activity, annotated: set[int]) -> None:
        track = [[round(p.lat, 6), round(p.lon, 6)] for p in activity.points]
        self._js(f"showTrack({json.dumps(track)});")
        self.show_presses(activity.presses, annotated)

    def show_presses(self, presses: list[PressPoint], annotated: set[int]) -> None:
        data = [
            {
                "index": p.index,
                "lat": p.lat,
                "lon": p.lon,
                "time": p.time.strftime("%H:%M:%S"),
                "annotated": p.index in annotated,
            }
            for p in presses
        ]
        self._js(f"showPresses({json.dumps(data)});")

    def show_db_notes(self, db: NotesDatabase | None) -> None:
        notes = []
        if db is not None:
            for wpt in db.waypoints:
                notes.append(
                    {
                        "lat": wpt.latitude,
                        "lon": wpt.longitude,
                        "name": wpt.name or (wpt.type or "note"),
                        "desc": wpt.description or "",
                        "color": CATEGORY_COLORS.get(wpt.type or "", CATEGORY_COLORS["other"]),
                    }
                )
        self._js(f"showNotes({json.dumps(notes)});")

    def focus_press(self, index: int, zoom: int = 17) -> None:
        self._js(f"focusPress({index}, {zoom});")

    def overview(self) -> None:
        self._js("overview();")

    def clear(self) -> None:
        self._js("clearAll();")
