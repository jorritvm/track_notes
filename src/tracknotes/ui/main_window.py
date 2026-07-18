"""Main window: map on the left, overview/wizard panel on the right."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from tracknotes.database import NotesDatabase
from tracknotes.map import MapWidget
from tracknotes.models import Activity, Annotation
from tracknotes.parsers import load_activity
from tracknotes.ui.annotation_panel import AnnotationPanel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TrackNotes")
        self.resize(1280, 800)

        self.settings = QSettings("tracknotes", "tracknotes")
        self.db: NotesDatabase | None = None
        self.activity: Activity | None = None
        self.annotated: set[int] = set()  # press indices already in the DB
        self.queue: list[int] = []  # press indices still to annotate
        self.queue_pos: int = 0

        # -- widgets ------------------------------------------------------
        self.map = MapWidget(self)
        self.map.markerClicked.connect(self._on_marker_clicked)

        self.overview_label = QLabel("Open an activity file (FIT or TCX) to get started.")
        self.overview_label.setWordWrap(True)
        self.overview_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        overview_page = QWidget()
        QVBoxLayout(overview_page).addWidget(self.overview_label)

        self.panel = AnnotationPanel(self)
        self.panel.saveClicked.connect(self._on_save)
        self.panel.skipClicked.connect(self._on_skip)
        self.panel.backClicked.connect(self._on_back)
        self.panel.stopClicked.connect(self._finish_annotation)

        self.stack = QStackedWidget()
        self.stack.addWidget(overview_page)  # page 0
        self.stack.addWidget(self.panel)  # page 1

        splitter = QSplitter()
        splitter.addWidget(self.map)
        splitter.addWidget(self.stack)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([950, 330])
        self.setCentralWidget(splitter)

        # -- toolbar ------------------------------------------------------
        toolbar = self.addToolBar("Main")
        toolbar.setMovable(False)

        open_action = QAction("Open activity…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_activity)
        toolbar.addAction(open_action)

        db_action = QAction("Database…", self)
        db_action.triggered.connect(self.choose_database)
        toolbar.addAction(db_action)

        self.annotate_action = QAction("Annotate presses", self)
        self.annotate_action.setEnabled(False)
        self.annotate_action.triggered.connect(self.start_annotation)
        toolbar.addAction(self.annotate_action)

        overview_action = QAction("Overview", self)
        overview_action.triggered.connect(self.map.overview)
        toolbar.addAction(overview_action)

        self.statusBar().showMessage("Ready")

        self._restore_database()

    # -- database ---------------------------------------------------------

    def _restore_database(self) -> None:
        stored = self.settings.value("db_path", type=str)
        if stored and Path(stored).exists():
            self._load_database(Path(stored))

    def _load_database(self, path: Path) -> None:
        try:
            self.db = NotesDatabase(path)
        except Exception as exc:  # corrupt/foreign file: report, don't crash
            QMessageBox.warning(self, "TrackNotes", f"Could not read database:\n{exc}")
            return
        self.settings.setValue("db_path", str(path))
        self.map.show_db_notes(self.db)
        self.statusBar().showMessage(
            f"Database: {path.name} ({len(self.db.waypoints)} notes)"
        )
        if self.activity:
            self._refresh_activity_state()

    def choose_database(self) -> None:
        start = str(self.db.path.parent) if self.db else str(Path.home())
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Choose or create notes database",
            str(Path(start) / "tracknotes-db.gpx"),
            "GPX files (*.gpx)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self._load_database(Path(path))

    def _ensure_database(self) -> bool:
        if self.db is None:
            QMessageBox.information(
                self,
                "TrackNotes",
                "First choose (or create) the GPX file that will store your notes.",
            )
            self.choose_database()
        return self.db is not None

    # -- activity ---------------------------------------------------------

    def open_activity(self) -> None:
        start = self.settings.value("activity_dir", str(Path.home()), type=str)
        path, _ = QFileDialog.getOpenFileName(
            self, "Open activity", start, "Activity files (*.fit *.tcx)"
        )
        if not path:
            return
        self.settings.setValue("activity_dir", str(Path(path).parent))
        try:
            self.activity = load_activity(path)
        except Exception as exc:
            QMessageBox.warning(self, "TrackNotes", f"Could not parse {Path(path).name}:\n{exc}")
            return
        self._finish_annotation(silent=True)
        self._refresh_activity_state()
        act = self.activity
        new = len(act.presses) - len(self.annotated)
        self.overview_label.setText(
            f"<b>{act.name}</b><br>{len(act.points)} track points<br><br>"
            f"{len(act.presses)} button press(es) found, {new} new.<br><br>"
            "Press <b>Annotate presses</b> to zoom in on each new point and add your note."
        )
        self.statusBar().showMessage(
            f"{act.name}: {len(act.presses)} press(es), {new} new"
        )

    def _refresh_activity_state(self) -> None:
        if not self.activity:
            return
        self.annotated = {
            p.index
            for p in self.activity.presses
            if self.db is not None and self.db.find_match(p) is not None
        }
        self.map.show_activity(self.activity, self.annotated)
        self.map.show_db_notes(self.db)
        self.annotate_action.setEnabled(
            any(p.index not in self.annotated for p in self.activity.presses)
        )

    # -- annotation wizard -------------------------------------------------

    def start_annotation(self) -> None:
        if not self.activity or not self._ensure_database():
            return
        self.queue = [p.index for p in self.activity.presses if p.index not in self.annotated]
        if not self.queue:
            QMessageBox.information(self, "TrackNotes", "All presses are already in the database.")
            return
        self.queue_pos = 0
        self.stack.setCurrentIndex(1)
        self._show_current()

    def _press_by_index(self, index: int):
        return next(p for p in self.activity.presses if p.index == index)

    def _show_current(self) -> None:
        press = self._press_by_index(self.queue[self.queue_pos])
        self.panel.show_point(self.queue_pos + 1, len(self.queue), press)
        self.map.focus_press(press.index)

    def _advance(self) -> None:
        if self.queue_pos + 1 < len(self.queue):
            self.queue_pos += 1
            self._show_current()
        else:
            self._finish_annotation()

    def _on_save(self, category: str, comment: str) -> None:
        press = self._press_by_index(self.queue[self.queue_pos])
        self.db.add_note(press, Annotation(category=category, comment=comment))
        self.annotated.add(press.index)
        self.statusBar().showMessage(f"Saved note for press {press.index} ({category})")
        self._advance()

    def _on_skip(self) -> None:
        self._advance()

    def _on_back(self) -> None:
        if self.queue_pos > 0:
            self.queue_pos -= 1
            self._show_current()

    def _on_marker_clicked(self, index: int) -> None:
        if self.stack.currentIndex() == 1 and index in self.queue:
            self.queue_pos = self.queue.index(index)
            self._show_current()
        else:
            press = self._press_by_index(index) if self.activity else None
            if press:
                state = "already in database" if index in self.annotated else "not yet annotated"
                self.statusBar().showMessage(
                    f"Press {index} at {press.time:%H:%M:%S} UTC — {state}"
                )

    def _finish_annotation(self, silent: bool = False) -> None:
        was_active = self.stack.currentIndex() == 1
        self.stack.setCurrentIndex(0)
        self.queue = []
        self.queue_pos = 0
        if self.activity:
            self._refresh_activity_state()
            self.map.overview()
        if was_active and not silent and self.db is not None:
            self.statusBar().showMessage(
                f"Done — database now holds {len(self.db.waypoints)} notes"
            )
