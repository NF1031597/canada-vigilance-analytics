"""Seriousness and outcome classification: TDD tests."""
import pandas as pd
import pytest
 
from canada_vigilance.seriousness import (
    classify_seriousness,
    serious_report_share,
    summarize_outcomes,
    summarize_seriousness,
)
 
 
def make_reports():
    return pd.DataFrame({
        "REPORT_ID": pd.Series(["R1", "R2", "R3", "R4", "R5", "R5"], dtype="string"),
        "SERIOUSNESS_ENG": ["Serious", "Not Serious", None, "Not Serious", " ", " "],
        "DEATH": [None, None, "1", None, None, None],
        "HOSP_REQUIRED": [None, None, None, "1", None, None],
        "OUTCOME_ENG": ["Death", "Recovered/resolved", "Death", None, "", ""],
    })
 
 
def test_label_is_used_when_present():
    result = classify_seriousness(make_reports())
    assert result[0] == "Serious"
    assert result[1] == "Not Serious"
 
 
def test_criterion_flag_makes_report_serious():
    result = classify_seriousness(make_reports())
    assert result[2] == "Serious"  # no label, but DEATH flag set
    assert result[3] == "Serious"  # labelled Not Serious, but hospitalized
 
 
def test_no_label_and_no_flags_is_unknown():
    assert classify_seriousness(make_reports())[4] == "Unknown"
 
 
def test_seriousness_summary_counts_each_report_once():
    result = summarize_seriousness(make_reports())
    assert result.to_dict("records") == [
        {"SERIOUSNESS_CLASS": "Serious", "REPORT_COUNT": 3},
        {"SERIOUSNESS_CLASS": "Not Serious", "REPORT_COUNT": 1},
        {"SERIOUSNESS_CLASS": "Unknown", "REPORT_COUNT": 1},
    ]
 
 
def test_outcome_summary_treats_blank_as_unknown():
    result = summarize_outcomes(make_reports())
    assert dict(zip(result["OUTCOME_ENG"], result["REPORT_COUNT"])) == {
        "Death": 2, "Unknown": 2, "Recovered/resolved": 1,
    }
 
 
def test_serious_report_share():
    assert serious_report_share(make_reports()) == pytest.approx(0.6)
 
 
def test_serious_report_share_of_empty_table_is_zero():
    empty = pd.DataFrame({
        "REPORT_ID": pd.Series([], dtype="string"),
        "SERIOUSNESS_ENG": pd.Series([], dtype="string"),
    })
    assert serious_report_share(empty) == 0.0
 
 
def test_works_with_shared_fixture(sample_reports):
    # R001 is labelled Serious, R002 has no label and no flags
    result = summarize_seriousness(sample_reports)
    assert dict(zip(result["SERIOUSNESS_CLASS"], result["REPORT_COUNT"])) == {
        "Serious": 1, "Unknown": 1,
    }
 
