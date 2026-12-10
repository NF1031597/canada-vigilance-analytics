
"""Reusable filtering functions for Canada Vigilance datasets."""

import pandas as pd


def filter_reports(
    reports: pd.DataFrame,
    gender: str | None = None,
    seriousness: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    """Filter reports by gender, seriousness, and received date."""

    filtered = reports.copy(deep=True)

    filters = [
        (gender, "GENDER_ENG"),
        (seriousness, "SERIOUSNESS_ENG"),
    ]

    for value, column in filters:
        if value is not None:
            if column not in filtered.columns:
                raise ValueError(f"Missing required column: {column}")
            filtered = filtered.loc[filtered[column] == value]

    if start_date is not None or end_date is not None:
        date_column = "DATRECEIVED"

        if date_column not in filtered.columns:
            raise ValueError(f"Missing required column: {date_column}")

        dates = pd.to_datetime(
            filtered[date_column],
            format="%d-%b-%y",
            errors="coerce",
        )

        if start_date is not None:
            start = pd.to_datetime(start_date)
            filtered = filtered.loc[dates >= start]
            dates = dates.loc[filtered.index]

        if end_date is not None:
            end = pd.to_datetime(end_date)
            filtered = filtered.loc[dates <= end]

    return filtered.copy()


def filter_reactions(
    reactions: pd.DataFrame,
    preferred_term: str | None = None,
    system_organ_class: str | None = None,
    report_ids: list[str] | None = None,
) -> pd.DataFrame:
    """Filter reactions by PT, SOC, and report identifiers."""

    filtered = reactions.copy(deep=True)

    filters = [
        (preferred_term, "PT_NAME_ENG"),
        (system_organ_class, "SOC_NAME_ENG"),
    ]

    for value, column in filters:
        if value is not None:
            if column not in filtered.columns:
                raise ValueError(f"Missing required column: {column}")
            filtered = filtered.loc[filtered[column] == value]

    if report_ids is not None:
        if "REPORT_ID" not in filtered.columns:
            raise ValueError("Missing required column: REPORT_ID")

        filtered = filtered.loc[
            filtered["REPORT_ID"].isin(report_ids)
        ]

    return filtered.copy()
