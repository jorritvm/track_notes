"""Activity file parsers. GPX exports carry no lap data, so only FIT and TCX are supported."""

from __future__ import annotations

from pathlib import Path

from tracknotes.models import Activity

SUPPORTED_SUFFIXES = (".fit", ".tcx")


def load_activity(path: str | Path) -> Activity:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".fit":
        from tracknotes.parsers.fit_parser import parse_fit

        return parse_fit(path)
    if suffix == ".tcx":
        from tracknotes.parsers.tcx_parser import parse_tcx

        return parse_tcx(path)
    raise ValueError(
        f"Unsupported activity format {suffix!r} — expected one of {SUPPORTED_SUFFIXES}. "
        "Note: GPX activity exports do not contain lap-button data."
    )
