"""Load the three Canada Vigilance CSV files with identifier-safe types."""

from pathlib import Path
from typing import Dict

import pandas as pd

from .schemas import CSV_DTYPES, EXPECTED_FILES

DataFrames = Dict[str, pd.DataFrame]
def _build_identifier_dtypes(
    headers: pd.Index, table_name: str
) -> dict[str, str]:
    """Map original CSV headers to their required identifier types."""
    identifier_types = CSV_DTYPES[table_name]
    result = {}

    for column in headers:
        normalized_name = column.strip()

        if normalized_name in identifier_types:
            result[column] = identifier_types[normalized_name]

    return result

def load_csv(path: str | Path, table_name: str) -> pd.DataFrame:
    """Load one CSV and preserve identifier columns as strings.

    Args:
        path: Path to the CSV file.
        table_name: One of ``reports``, ``report_drugs`` or ``reactions``.

    Raises:
        ValueError: If ``table_name`` is not a supported dataset.
        FileNotFoundError: If the requested file does not exist.
    """
    if table_name not in CSV_DTYPES:
        raise ValueError(f"Unsupported dataset name: {table_name!r}")

    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    try:
        headers = pd.read_csv(file_path, nrows=0).columns

        frame = pd.read_csv(
            file_path,
            dtype=_build_identifier_dtypes(headers, table_name),
            low_memory=False,
        )
    except pd.errors.EmptyDataError as exc:
        raise ValueError(f"Dataset file is empty: {file_path}") from exc
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"Could not decode {file_path}. Save the file as UTF-8 CSV and try again."
        ) from exc

    frame.columns = [str(column).strip() for column in frame.columns]
    return frame


def load_datasets(data_dir: str | Path) -> DataFrames:
    """Load all three required CSVs from ``data_dir``.

    Expected filenames are reports.csv, report_drugs.csv and reactions.csv.
    """
    directory = Path(data_dir)
    missing = [
        filename for filename in EXPECTED_FILES.values()
        if not (directory / filename).is_file()
    ]
    if missing:
        missing_text = ", ".join(missing)
        raise FileNotFoundError(
            f"Missing required dataset file(s) in {directory}: {missing_text}. "
            "Prepare the three public-data CSV files as described in the README."
        )

    return {
        name: load_csv(directory / filename, name)
        for name, filename in EXPECTED_FILES.items()
    }
