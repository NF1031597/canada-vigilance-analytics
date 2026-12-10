"""Relationship handling: TDD tests.
 
Main risk: one report has several drug rows and several reaction rows, so a
naive join of the three tables multiplies rows and inflates report counts.
Fixtures (sample_reports, sample_drugs, sample_reactions) come from conftest.py:
report R001 has 2 drugs and 3 reactions, R002 has 1 drug and 1 reaction.
"""
import pandas as pd
import pytest
 
from canada_vigilance.relationships import (
    build_report_level_dataset,
    count_reports_by_drug,
    count_reports_by_reaction,
    count_unique_reports,
)
 
 
def naive_join(reports, drugs, reactions):
    return reports.merge(drugs, on="REPORT_ID").merge(reactions, on="REPORT_ID")
 
 
# --- Report-level dataset keeps one row per report -------------------------
 
def test_naive_join_inflates_rows_but_report_level_dataset_does_not(
    sample_reports, sample_drugs, sample_reactions
):
    joined = naive_join(sample_reports, sample_drugs, sample_reactions)
    assert len(joined) == 7  # R001: 2 drugs x 3 reactions = 6, plus R002 = 1
 
    result = build_report_level_dataset(sample_reports, sample_drugs, sample_reactions)
    assert len(result) == len(sample_reports) == 2
    assert result["REPORT_ID"].is_unique
 
 
def test_report_level_dataset_counts_child_records(
    sample_reports, sample_drugs, sample_reactions
):
    result = build_report_level_dataset(
        sample_reports, sample_drugs, sample_reactions
    ).set_index("REPORT_ID")
 
    assert result.loc["R001", "drug_record_count"] == 2
    assert result.loc["R001", "reaction_record_count"] == 3
    assert result.loc["R001", "distinct_reaction_terms"] == 2  # Headache listed twice
    assert result.loc["R002", "drug_record_count"] == 1
 
 
def test_report_without_children_gets_zero_counts(sample_reports):
    no_drugs = pd.DataFrame(columns=["REPORT_DRUG_ID", "REPORT_ID", "DRUGNAME"])
    no_reactions = pd.DataFrame(columns=["REACTION_ID", "REPORT_ID", "PT_NAME_ENG"])
 
    result = build_report_level_dataset(sample_reports, no_drugs, no_reactions)
 
    assert len(result) == 2
    assert result["drug_record_count"].tolist() == [0, 0]
    assert result["reaction_record_count"].tolist() == [0, 0]
 
 
def test_orphan_child_rows_do_not_create_reports(sample_reports, sample_reactions):
    drugs = pd.DataFrame({
        "REPORT_DRUG_ID": ["D1", "D9"],
        "REPORT_ID": pd.Series(["R001", "R999"], dtype="string"),
        "DRUGNAME": ["Drug A", "Drug Z"],
    })
 
    result = build_report_level_dataset(sample_reports, drugs, sample_reactions)
 
    assert set(result["REPORT_ID"]) == {"R001", "R002"}
 
 
def test_duplicate_report_ids_raise(sample_reports, sample_drugs, sample_reactions):
    duplicated = pd.concat([sample_reports, sample_reports.iloc[[0]]], ignore_index=True)
 
    with pytest.raises(ValueError, match="unique"):
        build_report_level_dataset(duplicated, sample_drugs, sample_reactions)
 
 
def test_inputs_are_not_modified(sample_reports, sample_drugs, sample_reactions):
    before = sample_reports.copy(deep=True)
 
    build_report_level_dataset(sample_reports, sample_drugs, sample_reactions)
 
    pd.testing.assert_frame_equal(sample_reports, before)
 
 
# --- Identifier whitespace must not break the links --------------------------
 
def test_report_ids_with_whitespace_still_link(sample_reports, sample_reactions):
    drugs = pd.DataFrame({
        "REPORT_DRUG_ID": ["D1", "D2"],
        "REPORT_ID": pd.Series([" R001", "R002 "], dtype="string"),
        "DRUGNAME": ["Drug A", "Drug C"],
    })
 
    result = build_report_level_dataset(
        sample_reports, drugs, sample_reactions
    ).set_index("REPORT_ID")
 
    assert result.loc["R001", "drug_record_count"] == 1
    assert result.loc["R002", "drug_record_count"] == 1
 
 
def test_report_ids_differing_only_by_whitespace_are_duplicates(
    sample_reports, sample_drugs, sample_reactions
):
    reports = sample_reports.copy()
    reports["REPORT_ID"] = pd.Series(["R001", "R001 "], dtype="string")
 
    with pytest.raises(ValueError, match="unique"):
        build_report_level_dataset(reports, sample_drugs, sample_reactions)
 
 
# --- Counting distinct reports, never rows ------------------------------------
 
def test_count_unique_reports_on_inflated_join(
    sample_reports, sample_drugs, sample_reactions
):
    joined = naive_join(sample_reports, sample_drugs, sample_reactions)
    assert count_unique_reports(joined) == 2
 
 
def test_count_unique_reports_ignores_missing_ids():
    frame = pd.DataFrame({"REPORT_ID": pd.Series(["R001", None, "R001 "], dtype="string")})
    assert count_unique_reports(frame) == 1
 
 
def test_count_reports_by_drug_counts_each_report_once():
    drugs = pd.DataFrame({
        "REPORT_DRUG_ID": ["D1", "D2", "D3", "D4"],
        "REPORT_ID": pd.Series(["R001", "R001", "R002", "R002"], dtype="string"),
        # Drug A appears twice in R001 (suspect + concomitant) and with different case
        "DRUGNAME": ["Drug A", "DRUG A ", "Drug A", "Drug B"],
    })
 
    result = count_reports_by_drug(drugs)
 
    assert list(result.columns) == ["DRUGNAME", "REPORT_COUNT"]
    assert result.to_dict("records") == [
        {"DRUGNAME": "DRUG A", "REPORT_COUNT": 2},
        {"DRUGNAME": "DRUG B", "REPORT_COUNT": 1},
    ]
 
 
def test_count_reports_by_reaction_counts_each_report_once(sample_reactions):
    result = count_reports_by_reaction(sample_reactions)
 
    assert list(result.columns) == ["PT_NAME_ENG", "REPORT_COUNT"]
    counts = dict(zip(result["PT_NAME_ENG"], result["REPORT_COUNT"]))
    assert counts == {"Headache": 1, "Nausea": 1, "Rash": 1}  # not Headache: 2
 
 
def test_report_counts_never_exceed_number_of_reports(
    sample_reports, sample_drugs, sample_reactions
):
    joined = naive_join(sample_reports, sample_drugs, sample_reactions)
    total_reports = count_unique_reports(sample_reports)
 
    assert count_reports_by_drug(joined)["REPORT_COUNT"].max() <= total_reports
    assert count_reports_by_reaction(joined)["REPORT_COUNT"].max() <= total_reports
 
 
# --- Review fix: empty and whitespace-only identifiers ------------------------
 
def test_count_unique_reports_ignores_empty_and_whitespace_ids():
    frame = pd.DataFrame({
        "REPORT_ID": pd.Series(["R001", "", "   ", None, " R001 ", "R002"], dtype="string"),
    })
    assert count_unique_reports(frame) == 2
 
 
def test_count_reports_by_drug_ignores_empty_report_ids():
    drugs = pd.DataFrame({
        "REPORT_DRUG_ID": ["D1", "D2", "D3"],
        "REPORT_ID": pd.Series(["R001", "", "  "], dtype="string"),
        "DRUGNAME": ["Drug A", "Drug A", "Drug A"],
    })
    result = count_reports_by_drug(drugs)
    assert result.to_dict("records") == [{"DRUGNAME": "DRUG A", "REPORT_COUNT": 1}]
 
 
def test_count_reports_by_reaction_ignores_empty_ids_and_terms():
    reactions = pd.DataFrame({
        "REACTION_ID": ["X1", "X2", "X3"],
        "REPORT_ID": pd.Series(["R001", " ", "R002"], dtype="string"),
        "PT_NAME_ENG": ["Headache", "Headache", "  "],
    })
    result = count_reports_by_reaction(reactions)
    assert result.to_dict("records") == [{"PT_NAME_ENG": "Headache", "REPORT_COUNT": 1}]
 
