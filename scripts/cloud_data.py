"""Download and stage the verified public snapshot on the hosting server only."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
import hashlib
import json
import shutil

from scripts.prepare_data import prepare

SOURCE_URL = (
    "https://www.canada.ca/content/dam/hc-sc/migration/hc-sc/dhp-mps/"
    "alt_formats/zip/medeff/databasdon/extract_extrait.zip"
)
FILES = ("reports.csv", "report_drugs.csv", "reactions.csv", "provenance.json")
MAX_DOWNLOAD = 1024**3


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def download(url, destination):
    """Stream the archive to disk rather than loading it into memory."""
    total = 0
    with urlopen(url, timeout=120) as response, destination.open("wb") as out:
        while chunk := response.read(1024 * 1024):
            total += len(chunk)
            if total > MAX_DOWNLOAD:
                raise ValueError("Official archive exceeded the download size limit.")
            out.write(chunk)


def select_archive(outer, work, expected):
    """Accept the pinned inner archive, either directly or inside its wrapper."""
    if sha256(outer) == expected["sha256"]:
        inner = work / expected["source_archive"]
        outer.rename(inner)
        return inner
    with ZipFile(outer) as archive:
        matches = [item for item in archive.infolist()
                   if Path(item.filename).name == expected["source_archive"]]
        if len(matches) != 1:
            raise ValueError("The official archive no longer contains the verified snapshot. Maintainer review is required.")
        if matches[0].file_size > MAX_DOWNLOAD:
            raise ValueError("The nested archive exceeded the size limit.")
        inner = work / expected["source_archive"]
        with archive.open(matches[0]) as source, inner.open("wb") as out:
            shutil.copyfileobj(source, out, length=1024 * 1024)
    if sha256(inner) != expected["sha256"]:
        raise ValueError("The official snapshot checksum changed. Maintainer review is required.")
    return inner


def ensure_snapshot(root):
    """Prepare the pinned release once per server disk; never overwrite local data."""
    expected = json.loads((root / "docs/data-provenance.json").read_text())
    parent = root / "data/processed"
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / ("cloud-" + expected["sha256"][:16])
    if target.exists():
        if not all((target / name).is_file() and (target / name).stat().st_size for name in FILES):
            raise ValueError("Incomplete server cache; ask the maintainer to clear it.")
        existing = json.loads((target / "provenance.json").read_text())
        if existing["sha256"] != expected["sha256"] or existing["counts"] != expected["counts"]:
            raise ValueError("Server cache does not match the verified snapshot.")
        return target
    with TemporaryDirectory(dir=parent) as temporary:
        work = Path(temporary)
        outer = work / "download.zip"
        download(SOURCE_URL, outer)
        inner = select_archive(outer, work, expected)
        staged = work / "prepared"
        actual = prepare(inner, staged, date.fromisoformat(expected["initial_receipt_start"]),
                         date.fromisoformat(expected["initial_receipt_end"]))
        if actual["counts"] != expected["counts"] or actual["sha256"] != expected["sha256"]:
            raise ValueError("Prepared data does not match the verified public snapshot.")
        staged.rename(target)
    return target
