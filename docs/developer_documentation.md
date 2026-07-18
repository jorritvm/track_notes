# TrackNotes — developer documentation

## What the app does

TrackNotes turns manual lap-button presses recorded during a Garmin activity into
annotated waypoints ("trail notes") in a GPX file. The typical loop:

1. The user opens an activity file (`.fit` or `.tcx`).
2. The parser extracts the GPS track and the lap-button presses.
3. The map shows the track and one marker per press; presses already present in
   the notes database are marked as such.
4. An annotation wizard steps through each *new* press: the map zooms in, the
   user picks a category (blocked / difficult / great / other) and types a free
   comment, and the note is appended to the database file.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.13 | |
| Packaging | uv + hatchling | `uv sync` for the env, `uv build` for sdist/wheel |
| GUI | PyQt6 | Native desktop app, rich widget set |
| Map | Leaflet (vendored) in a `QWebEngineView` | OSM tiles, easy markers/popups; driven from Python over a `QWebChannel` bridge |
| FIT parsing | fitdecode | |
| TCX parsing | stdlib `xml.etree` | TCX is simple XML |
| GPX database | gpxpy | Read/write GPX 1.1 |
| Binary build | PyInstaller (`tracknotes.spec`) | Best current support for PyQt6 + QtWebEngine |

## Module layout and responsibilities

```
src/tracknotes/
├── __main__.py          entry point: QApplication, app icon, MainWindow
├── models.py            dataclasses + category constants shared by all layers
├── database.py          the GPX notes database (load/save/dedup/backup)
├── parsers/
│   ├── __init__.py      load_activity() dispatch on file extension
│   ├── fit_parser.py    FIT → Activity (fitdecode)
│   └── tcx_parser.py    TCX → Activity (ElementTree)
├── map/
│   ├── map_widget.py    MapWidget (QWebEngineView) + JS bridge
│   ├── map.html         Leaflet page loaded by the widget
│   └── leaflet/         vendored leaflet.js / leaflet.css
├── ui/
│   ├── main_window.py   MainWindow: toolbar, layout, wizard state machine
│   └── annotation_panel.py  AnnotationPanel: category + comment form
└── resources/           icon.png / icon.ico (the blue circle app icon)
```

### models.py — shared vocabulary

Plain dataclasses, no Qt or I/O:

- `TrackPoint` — lat/lon (+ optional time, elevation) of a track sample.
- `PressPoint` — a lap-button press: position, UTC time, 1-based index.
- `Annotation` — what the user entered: category + free-text comment.
- `Activity` — a parsed activity: name, source path, track points, presses.
- `CATEGORIES` / `CATEGORY_COLORS` — the four categories and their colors:
  blocked = red, difficult = orange, great = green, other = blue.
- `nearest_point()` — helper to snap a timestamp to the closest track point.

### parsers/ — activity files → Activity

`load_activity(path)` dispatches on extension. Both parsers produce the same
`Activity` shape, so everything downstream is format-agnostic. A "press" is a
manual lap trigger: in FIT, a `lap` message with `lap_trigger == "manual"`
(the final auto-generated lap is ignored); in TCX, a `<Lap>` boundary with
`TriggerMethod == "Manual"`. The press position is the track point nearest to
the lap end time.

### database.py — the notes database

`NotesDatabase` wraps a plain GPX 1.1 file of waypoints — deliberately a format
any GPX tool can open. Responsibilities:

- **Load/create** the file (`__init__`).
- **Write notes** (`add_note`): one waypoint per note, named
  `<ISO date> <comment>`, category stored in `<type>` and expressed as a Garmin
  Basecamp colored-circle `<sym>` (`Circle, Red` etc., see `data/NOGO.gpx` for
  the reference format) so the database renders as colored dots in Basecamp.
- **Deduplicate** (`find_match`): a press matches an existing waypoint when
  their timestamps are within `DEDUP_SECONDS` (5 s) or their positions within
  `DEDUP_METERS` (5 m). This is what makes re-importing the same ride (or the
  FIT after the TCX export) offer only new presses.
- **Backup** (`save` → `_backup_previous_version`): before the first save of a
  session overwrites the file, the previous version is copied to
  `<name>.<YYYYMMDD-HHMMSS>.gpx`.
- `waypoint_category(wpt)` maps a waypoint back to a category, from `<type>`
  or — for files created by Basecamp, which writes `<type>user</type>` — from
  the circle symbol.

### map/ — the Leaflet map

`MapWidget` extends `QWebEngineView` and loads the local `map.html` (Leaflet +
OSM tiles). Communication:

- **Python → JS**: `runJavaScript()` calls into functions defined by
  `map.html` (`showTrack`, `showPresses`, `showNotes`, `focusPress`,
  `overview`, `clearAll`). Calls made before the page is ready are queued and
  flushed on the JS `ready` signal.
- **JS → Python**: a `QWebChannel` bridge object; marker clicks arrive as the
  `markerClicked(index)` Qt signal.

The widget knows nothing about the wizard; it only renders state it is given.

### ui/ — windows and widgets

`MainWindow` owns all application state and orchestrates everything:

- toolbar actions (open activity, choose database, start annotation, overview);
- a `QSplitter` with the map on the left and a `QStackedWidget` on the right
  (page 0 = overview label, page 1 = the annotation panel);
- the wizard state machine: the queue of un-annotated press indices,
  save/skip/back/stop transitions, and jumping to a press when its map marker
  is clicked;
- persistence of the database path and last activity directory via `QSettings`.

`AnnotationPanel` is a dumb form (category combo with color swatches, comment
field, buttons) that communicates only through Qt signals; `MainWindow` decides
what the actions mean.

### Class/ownership hierarchy

```
QApplication (__main__)
└── MainWindow (QMainWindow)          state: NotesDatabase, Activity, queue
    ├── MapWidget (QWebEngineView)    signals: markerClicked
    │   └── _Bridge (QObject)         QWebChannel endpoint for map.html
    └── QStackedWidget
        ├── overview page (QLabel)
        └── AnnotationPanel (QWidget) signals: saveClicked, skipClicked,
                                               backClicked, stopClicked
```

Dependencies point one way: `ui` → `map`/`database`/`parsers` → `models`.
`models` imports nothing from the app; nothing imports from `ui`.

## Data files

- `data/` (git-ignored) holds sample activities: ride `22265356408` as FIT,
  TCX and GPX, plus `NOGO.gpx`, a Basecamp-authored waypoint file that serves
  as the reference for the database format.

## Building

- **Dev environment**: `uv sync` (also installs PyInstaller from the dev group).
- **sdist/wheel**: `uv build` → `dist/`.
- **Windows executable**: `uv run pyinstaller tracknotes.spec` →
  `dist/TrackNotes/TrackNotes.exe`. The spec bundles `map.html`, the vendored
  Leaflet assets and the icon under the same relative paths the source tree
  uses (`tracknotes/map`, `tracknotes/resources`), so path resolution code
  works identically frozen and unfrozen. One-folder mode is required in
  practice: QtWebEngine brings its own subprocess executable and resources.

The app icon (a plain blue circle) lives in `src/tracknotes/resources/`; it was
rendered with QPainter at 256×256 and saved as both `.png` and `.ico`.
