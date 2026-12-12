import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts import cloud_data


def expected_snapshot(root, content=b"test archive"):
    expected = {
        "source_archive": "cvponline_extract_20260831.zip",
        "sha256": hashlib.sha256(content).hexdigest(),
        "initial_receipt_start": "2024-01-01",
        "initial_receipt_end": "2025-12-31",
        "counts": {"reports": 1, "report_drugs": 1, "reactions": 1},
    }
    (root / "docs").mkdir()
    (root / "docs/data-provenance.json").write_text(json.dumps(expected))
    return expected


def test_nested_snapshot_is_prepared_and_cached(tmp_path, monkeypatch):
    data = b"test archive"
    expected = expected_snapshot(tmp_path, data)
    calls = []

    def fake_download(url, destination):
        calls.append(url)
        with ZipFile(destination, "w") as archive:
            archive.writestr("nested/" + expected["source_archive"], data)

    def fake_prepare(source, output, start, end):
        assert source.read_bytes() == data
        output.mkdir()
        for name in cloud_data.FILES[:-1]:
            (output / name).write_text("TEST\n1\n")
        (output / "provenance.json").write_text(json.dumps(expected))
        return expected

    monkeypatch.setattr(cloud_data, "download", fake_download)
    monkeypatch.setattr(cloud_data, "prepare", fake_prepare)
    target = cloud_data.ensure_snapshot(tmp_path)
    assert all((target / name).is_file() for name in cloud_data.FILES)
    assert cloud_data.ensure_snapshot(tmp_path) == target
    assert len(calls) == 1


def test_direct_archive(tmp_path):
    expected = expected_snapshot(tmp_path)
    outer = tmp_path / "download.zip"
    outer.write_bytes(b"test archive")
    assert cloud_data.select_archive(outer, tmp_path, expected).name == expected["source_archive"]


def test_changed_snapshot_fails_closed(tmp_path):
    expected = expected_snapshot(tmp_path)
    outer = tmp_path / "download.zip"
    with ZipFile(outer, "w") as archive:
        archive.writestr("nested/" + expected["source_archive"], b"changed")
    with pytest.raises(ValueError, match="checksum changed"):
        cloud_data.select_archive(outer, tmp_path, expected)
