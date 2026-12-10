"""Seriousness and outcome analysis.

A report is 'Serious' when SERIOUSNESS_ENG says so, or when any seriousness
criterion flag (death, hospitalization, ...) is set in the extract. Reports
with no label and no flag are 'Unknown', never silently 'Not Serious'.
All counts are distinct reports.

REFACTOR step: column names and labels as constants, shared
one-row-per-report and flag helpers. Behaviour unchanged.
"""

import pandas as pd

from .cleaning import clean_reports

REPORT_ID = "REPORT_ID"
SERIOUSNESS = "SERIOUSNESS_ENG"
OUTCOME = "OUTCOME_ENG"
SERIOUSNESS_CLASS = "SERIOUSNESS_CLASS"
REPORT_COUNT = "REPORT_COUNT"

SERIOUS = "Serious"
NOT_SERIOUS = "Not Serious"
UNKNOWN = "Unknown"

CRITERIA_COLUMNS = (
    "DEATH", "LIFE_THREATENING", "HOSP_REQUIRED",
    "DISABILITY", "CONGENITAL_ANOMALY", "OTHER_MEDICALLY_IMP_COND",
)
_FLAG_TRUE = {"1", "Y", "YES", "TRUE"}


def _one_row_per_report(reports: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_reports(reports)
    return cleaned.dropna(subset=[REPORT_ID]).drop_duplicates(subset=REPORT_ID)


def _flag_set(values: pd.Series) -> pd.Series:
    return values.astype("string").str.strip().str.upper().isin(_FLAG_TRUE).fillna(False)


def classify_seriousness(reports: pd.DataFrame) -> pd.Series:
    """Return 'Serious', 'Not Serious' or 'Unknown' for each row of reports."""
    if SERIOUSNESS in reports.columns:
        label = reports[SERIOUSNESS].astype("string").str.strip().str.lower()
    else:
        label = pd.Series(pd.NA, index=reports.index, dtype="string")

    any_criterion = pd.Series(False, index=reports.index)
    for column in CRITERIA_COLUMNS:
        if column in reports.columns:
            any_criterion |= _flag_set(reports[column])

    result = pd.Series(UNKNOWN, index=reports.index, dtype="string")
    result[(label == "not serious").fillna(False)] = NOT_SERIOUS
    result[(label == "serious").fillna(False) | any_criterion] = SERIOUS
    return result


def summarize_seriousness(reports: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per seriousness class (Serious, Not Serious, Unknown)."""
    frame = _one_row_per_report(reports)
    frame[SERIOUSNESS_CLASS] = classify_seriousness(frame)
    summary = frame.groupby(SERIOUSNESS_CLASS, as_index=False).agg(
        **{REPORT_COUNT: (REPORT_ID, "nunique")}
    )
    order = {SERIOUS: 0, NOT_SERIOUS: 1, UNKNOWN: 2}
    return summary.sort_values(SERIOUSNESS_CLASS, key=lambda s: s.map(order)).reset_index(drop=True)


def summarize_outcomes(reports: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per outcome, most frequent first. Missing outcome is 'Unknown'."""
    frame = _one_row_per_report(reports)
    frame[OUTCOME] = frame[OUTCOME].fillna(UNKNOWN)
    summary = frame.groupby(OUTCOME, as_index=False).agg(**{REPORT_COUNT: (REPORT_ID, "nunique")})
    return summary.sort_values([REPORT_COUNT, OUTCOME], ascending=[False, True]).reset_index(drop=True)


def serious_report_share(reports: pd.DataFrame) -> float:
    """Share of distinct reports classified as Serious (0.0 to 1.0)."""
    summary = summarize_seriousness(reports)
    total = summary[REPORT_COUNT].sum()
    serious = summary.loc[summary[SERIOUSNESS_CLASS] == SERIOUS, REPORT_COUNT].sum()
    return float(serious / total) if total else 0.0
