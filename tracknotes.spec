# PyInstaller spec: build with  uv run pyinstaller tracknotes.spec
# Produces a windowed one-folder app in dist/TrackNotes/ (one-folder because
# QtWebEngine ships a helper process and large resources that fit onefile badly).

a = Analysis(
    ["src/tracknotes/__main__.py"],
    pathex=["src"],
    datas=[
        ("src/tracknotes/map/map.html", "tracknotes/map"),
        ("src/tracknotes/map/leaflet", "tracknotes/map/leaflet"),
        ("src/tracknotes/resources", "tracknotes/resources"),
    ],
    hiddenimports=[],
    excludes=[],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="TrackNotes",
    icon="src/tracknotes/resources/icon.ico",
    console=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="TrackNotes",
)
