from datetime import datetime

from mark_and_cut import markers

FMT = "%Y-%m-%d-%H-%M-%S"
MOMENT = datetime(2026, 1, 2, 10, 0, 0)


def test_read_missing_file_returns_empty(tmp_path):
    assert markers.read(tmp_path / "missing.csv", FMT) == []


def test_read_keeps_valid_rows_and_skips_bad_ones(tmp_path):
    path = tmp_path / "markers.csv"
    path.write_text(
        "\n".join(
            [
                "2026-01-02-10-00-00,pic",
                "not-a-time,pic",
                "2026-01-02-10-00-01,sound",
                "2026-01-02-10-00-02,vid",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    warnings = []
    result = markers.read(path, FMT, on_warn=warnings.append)

    assert [marker.kind for marker in result] == [markers.PIC, markers.VID]
    assert len(warnings) == 2


def test_append_then_read_roundtrip(tmp_path):
    path = tmp_path / "markers.csv"
    markers.append(path, markers.Marker(MOMENT, markers.PIC), FMT)
    markers.append(path, markers.Marker(MOMENT, markers.VID), FMT)

    assert markers.read(path, FMT) == [
        markers.Marker(MOMENT, markers.PIC),
        markers.Marker(MOMENT, markers.VID),
    ]


def test_write_replaces_file_content(tmp_path):
    path = tmp_path / "markers.csv"
    markers.write(path, [markers.Marker(MOMENT, markers.VID)], FMT)
    markers.write(path, [], FMT)

    assert path.read_text(encoding="utf-8") == ""


def test_output_name_uses_kind_and_format(tmp_path):
    moment = datetime(2026, 1, 2, 10, 0, 0)

    assert markers.output_name(markers.Marker(moment, markers.PIC), FMT) == "2026-01-02-10-00-00.png"
    assert markers.output_name(markers.Marker(moment, markers.VID), FMT) == "2026-01-02-10-00-00.mp4"
