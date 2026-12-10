"""Shared text normalization and data quality summary utilities."""

from copy import deepcopy

import pandas as pd


def as_nullable_text(
    series: pd.Series,
    *,
    strip: bool = False,
    blank_as_na: bool = False,
) -> pd.Series:
    """Convert values to nullable strings using explicit policies."""
    values = series.astype("string")

    if strip:
        values = values.str.strip()

    if blank_as_na:
        values = values.mask(values.eq(""))

    return values


def summarize_missing_information(frame: pd.DataFrame) -> pd.DataFrame:
    """Return missing value counts and percentages for each column.

    Null, empty, and whitespace-only values are counted as missing.
    Explicit categories such as Unknown are preserved.
    Percentages use the total number of rows as the denominator.
    Empty datasets return zero percentages.

    The original DataFrame remains unchanged.
    """
    rows = len(frame)
    records = []

    for column in frame.columns:
        normalized = as_nullable_text(
            frame[column],
            strip=True,
            blank_as_na=True,
        )
        missing_count = int(normalized.isna().sum())
        missing_percentage = missing_count / rows * 100 if rows else 0.0

        records.append({
            "column": column,
            "missing_count": missing_count,
            "missing_percentage": missing_percentage,
        })

    return pd.DataFrame(
        records,
        columns=["column", "missing_count", "missing_percentage"],
    )


def summarize_data_quality(
    datasets: dict[str, pd.DataFrame],
    validation: dict,
) -> dict:
    """Extend existing validation results with missing information.

    Reuse record counts, schema checks, primary key checks, and
    relationship checks without recalculating validation results.

    Return an independent summary without modifying the input
    datasets or the original validation report.
    """
    summary = deepcopy(validation)

    summary["missing_information"] = {
        name: summarize_missing_information(frame)
        for name, frame in datasets.items()
    }

    return summary
