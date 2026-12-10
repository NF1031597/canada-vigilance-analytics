
"""Summary functions for adverse reaction data."""

import pandas as pd


def _summarize_reactions(
    reactions: pd.DataFrame,
    group_column: str,
) -> pd.DataFrame:
    """Group reactions and count reaction records and unique reports."""

    required_columns = {group_column, "REPORT_ID"}
    missing_columns = required_columns.difference(reactions.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    summary = (
        reactions.groupby(group_column, dropna=False)
        .agg(
            reaction_count=("REPORT_ID", "size"),
            report_count=("REPORT_ID", "nunique"),
        )
        .reset_index()
    )

    return summary.sort_values(
        by="reaction_count",
        ascending=False,
        na_position="last",
    ).reset_index(drop=True)


def summarize_preferred_terms(reactions: pd.DataFrame) -> pd.DataFrame:
    """Summarize adverse reactions by preferred term (PT)."""

    return _summarize_reactions(reactions, "PT_NAME_ENG")


def summarize_system_organ_classes(
    reactions: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize adverse reactions by system organ class (SOC)."""

    return _summarize_reactions(reactions, "SOC_NAME_ENG")
