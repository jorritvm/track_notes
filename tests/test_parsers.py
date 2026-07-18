"""Sanity check: FIT and TCX exports of the same ride must yield the same presses.

Run with: uv run python tests/test_parsers.py
"""

from pathlib import Path

from gpxpy.geo import haversine_distance

from tracknotes.parsers import load_activity

DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    fit = load_activity(DATA / "22265356408_ACTIVITY.fit")
    tcx = load_activity(DATA / "activity_22265356408.tcx")

    print(f"FIT: {len(fit.points)} track points, {len(fit.presses)} presses")
    print(f"TCX: {len(tcx.points)} track points, {len(tcx.presses)} presses")

    assert len(fit.presses) == 2, fit.presses
    assert len(tcx.presses) == 2, tcx.presses

    for fp, tp in zip(fit.presses, tcx.presses):
        dt = abs((fp.time - tp.time).total_seconds())
        dist = haversine_distance(fp.lat, fp.lon, tp.lat, tp.lon)
        print(
            f"press {fp.index}: FIT {fp.time:%H:%M:%S} ({fp.lat:.6f}, {fp.lon:.6f})"
            f"  TCX {tp.time:%H:%M:%S} ({tp.lat:.6f}, {tp.lon:.6f})"
            f"  dt={dt:.0f}s dist={dist:.1f}m"
        )
        assert dt <= 5, f"press {fp.index}: times differ by {dt}s"
        assert dist <= 25, f"press {fp.index}: positions differ by {dist:.1f}m"

    expected = ["10:37:53", "11:18:04"]
    got = [p.time.strftime("%H:%M:%S") for p in fit.presses]
    assert got == expected, f"expected press times {expected}, got {got}"

    print("OK")


if __name__ == "__main__":
    main()
