"""Non-destructive cleaning helpers for report-level data."""

import pandas as pd

from .data_quality import as_nullable_text
from .schemas import CSV_DTYPES

DATE_COLUMNS = ("DATRECEIVED", "DATINTRECEIVED")
TEXT_COLUMNS = (
    "GENDER_ENG", "OUTCOME_ENG", "SERIOUSNESS_ENG", "REPORT_TYPE_ENG",
    "REPORTER_TYPE_ENG", "SOURCE_ENG", "AGE_UNIT_ENG",
)


def clean_reports(reports: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of reports without dropping rows.

    The source date format is commonly ``02-JAN-24``. Missing values are
    retained as missing; they are not silently replaced with a category.
    """
    cleaned = reports.copy(deep=True)

    for column in CSV_DTYPES["reports"]:
        if column in cleaned.columns:
            cleaned[column] = as_nullable_text(cleaned[column], strip=True)

    for column in DATE_COLUMNS:
        if column in cleaned.columns:
            cleaned[column] = pd.to_datetime(
                cleaned[column], format="%d-%b-%y", errors="coerce"
            )
    
    for column in ["AGE", "AGE_Y"]:
        if column in cleaned.columns:
            cleaned[column] = clean_numeric_column(cleaned[column], minimum=0)

    for column in TEXT_COLUMNS:
        if column in cleaned.columns:
            cleaned[column] = as_nullable_text(
                cleaned[column], strip=True, blank_as_na=True
            )

    return cleaned


def clean_numeric_column(series, minimum=None):
    """Convert numeric values and mask values below the minimum."""
    values = pd.to_numeric(series, errors="coerce")

    if minimum is not None:
        values = values.mask(values < minimum)

    return values
