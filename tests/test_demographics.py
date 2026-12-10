"""Demographic summaries: tests."""
import pandas as pd

from canada_vigilance.demographics import (
    assign_age_group,
    summarize_reports_by_age_group,
    summarize_reports_by_sex,
)


def make_reports():
    return pd.DataFrame({
        "REPORT_ID": pd.Series(["R1", "R2", "R3", "R4", "R5", "R5"], dtype="string"),
        "GENDER_ENG": ["Female", "Male", "Female", None, " ", " "],  # R5 duplicated
        "AGE_Y": [10, 30, 70, None, -4, -4],
    })


def test_sex_summary_counts_each_report_once():
    result = summarize_reports_by_sex(make_reports())
    assert result.to_dict("records") == [
        {"GENDER_ENG": "Female", "REPORT_COUNT": 2},
        {"GENDER_ENG": "Unknown", "REPORT_COUNT": 2},
        {"GENDER_ENG": "Male", "REPORT_COUNT": 1},
    ]


def test_age_group_boundaries():
    groups = assign_age_group(pd.Series([0, 17, 18, 44, 45, 64, 65, 101]))
    assert groups.tolist() == ["0-17", "0-17", "18-44", "18-44", "45-64", "45-64", "65+", "65+"]


def test_missing_and_impossible_ages_are_unknown():
    groups = assign_age_group(pd.Series([None, -4, "abc", 250]))
    assert groups.tolist() == ["Unknown"] * 4


def test_age_summary_is_in_age_order_with_unknown_last():
    result = summarize_reports_by_age_group(make_reports())
    assert result["AGE_GROUP"].tolist() == ["0-17", "18-44", "65+", "Unknown"]
    assert result["REPORT_COUNT"].sum() == 5


def test_uses_shared_fixture(sample_reports):
    result = summarize_reports_by_sex(sample_reports)
    assert dict(zip(result["GENDER_ENG"], result["REPORT_COUNT"])) == {"Female": 1, "Unknown": 1}
