"""Initial reusable analytical summaries."""

import pandas as pd

from .cleaning import clean_reports
from .data_quality import as_nullable_text


def summarize_monthly_reports(reports: pd.DataFrame) -> pd.DataFrame:
    """Count unique reports by initial receipt month.

    Missing or invalid initial receipt dates and missing or blank
    report identifiers are excluded from the monthly counts.

    Args:
        reports: Report-level DataFrame containing REPORT_ID and
            DATINTRECEIVED.

    Returns:
        A DataFrame containing REPORT_MONTH and REPORT_COUNT,
        sorted chronologically.

    Raises:
        ValueError: If either required column is missing.

    The original input DataFrame remains unchanged.
    """
    cleaned = clean_reports(reports)

    required_columns = {"REPORT_ID", "DATINTRECEIVED"}
    if not required_columns.issubset(cleaned.columns):
        raise ValueError("reports must contain REPORT_ID and DATINTRECEIVED")

    valid = cleaned.dropna(subset=["DATINTRECEIVED", "REPORT_ID"])
    valid = valid.loc[valid["REPORT_ID"].ne("")].copy()

    valid["REPORT_MONTH"] = (
        valid["DATINTRECEIVED"].dt.to_period("M").astype("string")
    )

    return (
        valid.groupby("REPORT_MONTH", as_index=False)
        .agg(REPORT_COUNT=("REPORT_ID", "nunique"))
        .sort_values("REPORT_MONTH")
        .reset_index(drop=True)
    )


_INVOLVEMENT_LABELS = {
    "suspect": "Suspect",
    "concomitant": "Concomitant",
    "vaccine given on same day": "Vaccine given on same day",
}


def _prepare_drug_records(
    report_drugs: pd.DataFrame,
    product_columns: tuple[str, ...] = (),
) -> pd.DataFrame:
    """Normalize required fields without modifying source records."""
    columns = [
        "REPORT_ID",
        "DRUGINVOLV_ENG",
        *product_columns,
    ]

    data = report_drugs[columns].copy()

    for column in columns:
        data[column] = as_nullable_text(
            data[column],
            strip=True,
            blank_as_na=True,
        )

    categories = data["DRUGINVOLV_ENG"].str.casefold()

    data["DRUGINVOLV_ENG"] = (
        categories.map(_INVOLVEMENT_LABELS)
        .fillna("Unknown")
        .mask(categories.isna(), "Missing")
    )

    return data.dropna(subset=["REPORT_ID"])


def summarize_products(
    report_drugs: pd.DataFrame,
    involvement: str | None = None,
) -> pd.DataFrame:
    """Rank products by distinct associated report identifiers.

    Known product IDs take precedence over normalized names.
    Missing product IDs use separate name-based fallback groups.
    An optional involvement category restricts the ranking.

    Reporting frequency does not establish causation,
    incidence rates, or comparative drug safety.
    """
    data = _prepare_drug_records(
        report_drugs,
        product_columns=("DRUG_PRODUCT_ID", "DRUGNAME"),
    )

    data["DRUGNAME"] = data["DRUGNAME"].str.upper()

    names = (
        data.dropna(subset=["DRUG_PRODUCT_ID", "DRUGNAME"])
        .groupby("DRUG_PRODUCT_ID")["DRUGNAME"]
        .min()
    )

    if involvement is not None:
        labels = {
            **_INVOLVEMENT_LABELS,
            "missing": "Missing",
            "unknown": "Unknown",
        }

        key = involvement.strip().casefold()

        if key not in labels:
            raise ValueError("Unsupported involvement category")

        data = data.loc[
            data["DRUGINVOLV_ENG"].eq(labels[key])
        ]

    known = (
        data.dropna(subset=["DRUG_PRODUCT_ID"])
        .groupby("DRUG_PRODUCT_ID", as_index=False)
        .agg(REPORT_COUNT=("REPORT_ID", "nunique"))
    )

    known["DRUGNAME"] = (
        known["DRUG_PRODUCT_ID"]
        .map(names)
        .astype("string")
        .fillna(known["DRUG_PRODUCT_ID"])
    )

    fallback = (
        data.loc[data["DRUG_PRODUCT_ID"].isna()]
        .dropna(subset=["DRUGNAME"])
        .groupby("DRUGNAME", as_index=False)
        .agg(REPORT_COUNT=("REPORT_ID", "nunique"))
    )

    fallback["DRUG_PRODUCT_ID"] = pd.Series(
        pd.NA, index=fallback.index, dtype="string"
    )

    output = pd.concat(
        [known, fallback], ignore_index=True
    )

    return (
        output[["DRUG_PRODUCT_ID", "DRUGNAME", "REPORT_COUNT"]]
        .sort_values(
            ["REPORT_COUNT", "DRUG_PRODUCT_ID", "DRUGNAME"],
            ascending=[False, True, True],
            na_position="last",
        )
        .reset_index(drop=True)
    )


def summarize_product_involvement(
    report_drugs: pd.DataFrame,
) -> pd.DataFrame:
    """Count distinct reports per involvement category.

    Reports may appear in multiple categories, so totals
    across categories are not necessarily additive.
    The original input DataFrame remains unchanged.
    """
    data = _prepare_drug_records(report_drugs)

    return (
        data.groupby("DRUGINVOLV_ENG", as_index=False)
        .agg(REPORT_COUNT=("REPORT_ID", "nunique"))
        .sort_values(
            ["REPORT_COUNT", "DRUGINVOLV_ENG"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )
