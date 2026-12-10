"""Demographic summaries.

Counts distinct reports by sex and age group. Report-level fields are read
from the reports table only, so counts are never inflated by drug or reaction
rows.

REFACTOR step: column names, bins and labels as constants, shared
one-row-per-report helper. Behaviour unchanged.
"""

import pandas as pd

from .cleaning import clean_reports

REPORT_ID = "REPORT_ID"
SEX = "GENDER_ENG"
AGE_YEARS = "AGE_Y"
AGE_GROUP = "AGE_GROUP"
REPORT_COUNT = "REPORT_COUNT"
UNKNOWN = "Unknown"

AGE_BINS = [0, 18, 45, 65, 130]
AGE_LABELS = ["0-17", "18-44", "45-64", "65+"]


def _one_row_per_report(reports: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_reports(reports)
    return cleaned.dropna(subset=[REPORT_ID]).drop_duplicates(subset=REPORT_ID)


def assign_age_group(ages: pd.Series) -> pd.Series:
    """Map ages in years to age groups. Missing or impossible ages become 'Unknown'."""
    numeric = pd.to_numeric(ages, errors="coerce")
    numeric = numeric.where((numeric >= 0) & (numeric < AGE_BINS[-1]))
    groups = pd.cut(numeric, bins=AGE_BINS, labels=AGE_LABELS, right=False)
    return groups.astype("string").fillna(UNKNOWN)


def summarize_reports_by_sex(reports: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per sex, most frequent first. Missing sex is 'Unknown'."""
    frame = _one_row_per_report(reports)
    frame[SEX] = frame[SEX].fillna(UNKNOWN)
    summary = frame.groupby(SEX, as_index=False).agg(**{REPORT_COUNT: (REPORT_ID, "nunique")})
    return summary.sort_values([REPORT_COUNT, SEX], ascending=[False, True]).reset_index(drop=True)


def summarize_reports_by_age_group(reports: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per age group, youngest first and 'Unknown' last."""
    frame = _one_row_per_report(reports)
    frame[AGE_GROUP] = assign_age_group(frame[AGE_YEARS])
    summary = frame.groupby(AGE_GROUP, as_index=False).agg(**{REPORT_COUNT: (REPORT_ID, "nunique")})
    order = {label: position for position, label in enumerate(AGE_LABELS + [UNKNOWN])}
    return summary.sort_values(AGE_GROUP, key=lambda s: s.map(order)).reset_index(drop=True)
