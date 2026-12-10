"""Relationship-safe aggregations that preserve one row per report.
 
One report (REPORT_ID) can have many drug rows and many reaction rows. Joining
the three tables directly multiplies rows and inflates report counts, so every
function here either keeps one row per report or counts distinct REPORT_IDs.
"""
 
import pandas as pd
 
REPORT_ID = "REPORT_ID"
DRUG_NAME = "DRUGNAME"
REACTION_TERM = "PT_NAME_ENG"
REPORT_COUNT = "REPORT_COUNT"
 
 
def _normalize_report_ids(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with REPORT_ID as trimmed strings, so keys match across tables."""
    return frame.assign(**{REPORT_ID: frame[REPORT_ID].astype("string").str.strip()})
 
 
def _valid_report_ids(frame: pd.DataFrame) -> pd.Series:
    """Trimmed REPORT_IDs with empty or whitespace-only values set to missing."""
    ids = _normalize_report_ids(frame)[REPORT_ID]
    return ids.mask(ids.eq(""))
 
 
def _count_distinct_reports(
    frame: pd.DataFrame, group_column: str, uppercase: bool = False
) -> pd.DataFrame:
    """Distinct reports per value of ``group_column``, most frequent first.
 
    Rows with a missing, empty or whitespace-only report id or group value
    are ignored.
    """
    values = frame[group_column].astype("string").str.strip()
    if uppercase:
        values = values.str.upper()
 
    pairs = pd.DataFrame({
        REPORT_ID: _valid_report_ids(frame),
        group_column: values.mask(values.eq("")),
    }).dropna()
 
    counts = pairs.groupby(group_column, as_index=False).agg(
        **{REPORT_COUNT: (REPORT_ID, "nunique")}
    )
    return counts.sort_values(
        [REPORT_COUNT, group_column], ascending=[False, True]
    ).reset_index(drop=True)
 
 
def summarize_drugs_by_report(report_drugs: pd.DataFrame) -> pd.DataFrame:
    """Aggregate drug records to one row per REPORT_ID."""
    return (
        _normalize_report_ids(report_drugs)
        .groupby(REPORT_ID, dropna=False)
        .agg(
            drug_record_count=("REPORT_DRUG_ID", "size"),
            distinct_drug_names=(DRUG_NAME, "nunique"),
        )
        .reset_index()
    )
 
 
def summarize_reactions_by_report(reactions: pd.DataFrame) -> pd.DataFrame:
    """Aggregate reaction records to one row per REPORT_ID."""
    return (
        _normalize_report_ids(reactions)
        .groupby(REPORT_ID, dropna=False)
        .agg(
            reaction_record_count=("REACTION_ID", "size"),
            distinct_reaction_terms=(REACTION_TERM, "nunique"),
        )
        .reset_index()
    )
 
 
def build_report_level_dataset(
    reports: pd.DataFrame,
    report_drugs: pd.DataFrame,
    reactions: pd.DataFrame,
) -> pd.DataFrame:
    """Join child-table summaries to reports without creating row multiplication.
 
    The output stays at report grain: exactly one row per source report.
    Drug and reaction child tables are aggregated independently before merging.
    Child rows whose REPORT_ID is not in ``reports`` are left out.
 
    Raises:
        ValueError: If ``reports`` has a duplicated REPORT_ID (after trimming).
    """
    reports = _normalize_report_ids(reports)
    if reports[REPORT_ID].duplicated().any():
        raise ValueError("reports.REPORT_ID must be unique before report-level aggregation")
 
    result = reports.merge(
        summarize_drugs_by_report(report_drugs),
        how="left", on=REPORT_ID, validate="one_to_one",
    )
    result = result.merge(
        summarize_reactions_by_report(reactions),
        how="left", on=REPORT_ID, validate="one_to_one",
    )
 
    count_columns = (
        "drug_record_count", "distinct_drug_names",
        "reaction_record_count", "distinct_reaction_terms",
    )
    for column in count_columns:
        result[column] = result[column].fillna(0).astype("int64")
 
    return result
 
 
def count_unique_reports(frame: pd.DataFrame) -> int:
    """Number of distinct reports in any table, joined or not.
 
    Missing, empty and whitespace-only report ids are not counted.
    """
    return int(_valid_report_ids(frame).dropna().nunique())
 
 
def count_reports_by_drug(report_drugs: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per drug name (trimmed, compared in uppercase).
 
    A drug listed twice in the same report counts once for that report.
    """
    return _count_distinct_reports(report_drugs, DRUG_NAME, uppercase=True)
 
 
def count_reports_by_reaction(reactions: pd.DataFrame) -> pd.DataFrame:
    """Distinct reports per reaction term (PT_NAME_ENG)."""
    return _count_distinct_reports(reactions, REACTION_TERM)
 
