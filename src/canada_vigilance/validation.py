"""Schema, primary-key and foreign-key checks for the source datasets."""

from typing import Any, Dict

import pandas as pd

from .data_quality import as_nullable_text
from .schemas import PRIMARY_KEYS, REQUIRED_COLUMNS


def _validate_relationships(
    datasets: Dict[str, pd.DataFrame],
) -> dict[str, Any]:
    """Check missing and orphan foreign keys in child datasets."""
    relationships = {}

    reports = datasets.get("reports")
    report_ids = None

    if (
        reports is not None
        and "REPORT_ID" in reports.columns
        and reports["REPORT_ID"].notna().all()
    ):
        report_ids = set(as_nullable_text(reports["REPORT_ID"]))

    for table_name, prefix in (
        ("report_drugs", "drug"),
        ("reactions", "reaction"),
    ):
        missing_key = f"{prefix}_rows_with_missing_report_id"
        unknown_key = f"{prefix}_rows_with_unknown_report_id"

        relationships[missing_key] = None
        relationships[unknown_key] = None

        child = datasets.get(table_name)

        if child is None or "REPORT_ID" not in child.columns:
            continue

        child_ids = as_nullable_text(child["REPORT_ID"])

        relationships[missing_key] = int(child_ids.isna().sum())

        if report_ids is not None:
            relationships[unknown_key] = int(
                (~child_ids.isin(report_ids) & child_ids.notna()).sum()
            )

    return relationships


def _validate_table(
    datasets: Dict[str, pd.DataFrame],
    table_name: str,
) -> dict[str, Any]:
    """Validate required columns and primary keys for one table."""
    if table_name not in datasets:
        return {
            "present": False,
            "missing_columns": sorted(REQUIRED_COLUMNS[table_name]),
            "rows": 0,
            "null_primary_key_count": None,
            "duplicate_primary_key_count": None,
        }

    frame = datasets[table_name]
    missing_columns = sorted(
        REQUIRED_COLUMNS[table_name] - set(frame.columns)
    )
    primary_key = PRIMARY_KEYS[table_name]

    if primary_key in frame.columns:
        null_key_count = int(frame[primary_key].isna().sum())
        duplicate_key_count = int(
            frame[primary_key].dropna().duplicated().sum()
        )
    else:
        null_key_count = None
        duplicate_key_count = None

    return {
        "present": True,
        "missing_columns": missing_columns,
        "rows": int(len(frame)),
        "null_primary_key_count": null_key_count,
        "duplicate_primary_key_count": duplicate_key_count,
    }


def validate_datasets(datasets: Dict[str, pd.DataFrame]) -> dict[str, Any]:
    """Return a validation report without modifying any input DataFrame.

    ``valid`` is False if required tables/columns are missing, primary keys are
    null or duplicated, or child rows refer to unknown reports.
    """
    table_results = {
        name: _validate_table(datasets, name)
        for name in set(REQUIRED_COLUMNS)
    }

    relationships = _validate_relationships(datasets)

    table_errors = any(
        (not result["present"])
        or bool(result["missing_columns"])
        or result["null_primary_key_count"] not in (None, 0)
        or result["duplicate_primary_key_count"] not in (None, 0)
        for result in table_results.values()
    )
    relationship_errors = any(
        value not in (None, 0) for value in relationships.values()
    )

    return {
        "valid": not table_errors and not relationship_errors,
        "tables": table_results,
        "relationships": relationships,
    }


def validation_summary_frame(report: dict[str, Any]) -> pd.DataFrame:
    """Convert the table portion of a validation report into a DataFrame."""
    rows = []
    for name, result in report["tables"].items():
        rows.append({
            "table": name,
            "present": result["present"],
            "rows": result["rows"],
            "missing_columns": ", ".join(result["missing_columns"]),
            "null_primary_key_count": result["null_primary_key_count"],
            "duplicate_primary_key_count": result["duplicate_primary_key_count"],
        })
    return pd.DataFrame(rows)
