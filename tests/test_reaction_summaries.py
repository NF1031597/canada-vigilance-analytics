
import pandas as pd
import pytest

from canada_vigilance.reaction_summaries import (
    summarize_preferred_terms,
    summarize_system_organ_classes,
)


def test_summarize_preferred_terms_counts_reactions_and_reports(
    sample_reactions,
):
    result = summarize_preferred_terms(sample_reactions)

    headache = result.loc[
        result["PT_NAME_ENG"] == "Headache"
    ].iloc[0]

    assert headache["reaction_count"] == 2
    assert headache["report_count"] == 1


def test_summarize_system_organ_classes_counts_reactions_and_reports(
    sample_reactions,
):
    result = summarize_system_organ_classes(sample_reactions)

    nervous_system = result.loc[
        result["SOC_NAME_ENG"] == "Nervous system"
    ].iloc[0]

    assert nervous_system["reaction_count"] == 2
    assert nervous_system["report_count"] == 1


def test_summaries_include_all_expected_groups(sample_reactions):
    pt_result = summarize_preferred_terms(sample_reactions)
    soc_result = summarize_system_organ_classes(sample_reactions)

    assert set(pt_result["PT_NAME_ENG"]) == {
        "Headache", "Nausea", "Rash"
    }

    assert set(soc_result["SOC_NAME_ENG"]) == {
        "Nervous system", "Gastrointestinal", "Skin"
    }


def test_summarize_preferred_terms_raises_error_if_column_is_missing():
    reactions = pd.DataFrame({
        "REPORT_ID": ["R001"],
        "SOC_NAME_ENG": ["Nervous system"],
    })

    with pytest.raises(ValueError, match="PT_NAME_ENG"):
        summarize_preferred_terms(reactions)


def test_summarize_system_organ_classes_raises_error_if_column_is_missing():
    reactions = pd.DataFrame({
        "REPORT_ID": ["R001"],
        "PT_NAME_ENG": ["Headache"],
    })

    with pytest.raises(ValueError, match="SOC_NAME_ENG"):
        summarize_system_organ_classes(reactions)
