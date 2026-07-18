# TrackNotes

Annotate Garmin lap-button presses from a ride and collect them in a GPX database of trail notes.

<!-- TOC -->
* [TrackNotes](#tracknotes)
  * [How it works](#how-it-works)
  * [Screenshots](#screenshots)
  * [Developer instructions](#developer-instructions)
    * [Set up a local copy](#set-up-a-local-copy)
    * [Build a source tarball / wheel](#build-a-source-tarball--wheel)
    * [Build a Windows executable](#build-a-windows-executable)
  * [Author](#author)
<!-- TOC -->

## How it works
While riding, press the lap button on your Garmin whenever you pass something worth remembering: a blocked path, an overgrown track, a great new trail... 
Afterwards, open the activity file (FIT or TCX) in TrackNotes: it finds every press, shows it on a map, and walks you through annotating each one with a category and a comment. 

Notes are stored as waypoints in a plain GPX 1.1 file with Garmin Basecamp-style colored circle symbols 
(red = blocked, orange = difficult, green = great, blue = other), so the database opens nicely in Basecamp or any other GPX tool. 

Re-importing the same ride recognizes notes you already made, and every save keeps a timestamped backup of the previous database version.

## Screenshots
[<img src="docs/screenshot_main.png" width="300"/>](docs/screenshot_main.png)


## Developer instructions

Requires Python 3.13+ and [uv](https://docs.astral.sh/uv/).

### Set up a local copy

```
git clone <repo-url>
cd track_notes
uv sync
```

Run the app with:

```
uv run tracknotes
```

Run the parser sanity check with:

```
uv run python tests/test_parsers.py
```

### Build a source tarball / wheel

```
uv build
```

This writes `track_notes-<version>.tar.gz` (sdist) and a wheel to `dist/`.

### Build a Windows executable

The build uses [PyInstaller](https://pyinstaller.org/) (installed as a dev dependency by `uv sync`) with the checked-in `tracknotes.spec`:

```
uv run pyinstaller tracknotes.spec
```

The result is a self-contained folder `dist/TrackNotes/` with `TrackNotes.exe` inside — zip and ship that whole folder. A one-folder build is used (rather than one-file) because Qt WebEngine ships its own helper process and large resource files.

## Author
Jorrit Vander Mynsbrugge