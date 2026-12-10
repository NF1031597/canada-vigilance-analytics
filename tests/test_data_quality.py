
import pandas as pd

from canada_vigilance.cleaning import clean_reports
from canada_vigilance.validation import (
    validate_datasets,
    validation_summary_frame,
)


def test_cleaning_preserves_identifier_values():
    reports = pd.DataFrame({
        "REPORT_ID": [" 001 ", None, ""],
        "REPORT_NO": [" 001234567 ", "EDB_12345678", None],
    })

    original = reports.copy(deep=True)
    result = clean_reports(reports)

    assert result.loc[0, "REPORT_ID"] == "001"
    assert result.loc[0, "REPORT_NO"] == "001234567"
    assert result.loc[1, "REPORT_NO"] == "EDB_12345678"
    assert pd.isna(result.loc[1, "REPORT_ID"])
    assert result.loc[2, "REPORT_ID"] == ""

    pd.testing.assert_frame_equal(reports, original)


def test_cleaning_normalizes_optional_text():
    reports = pd.DataFrame({
        "GENDER_ENG": [" Female ", "   ", None],
    })

    result = clean_reports(reports)

    assert result.loc[0, "GENDER_ENG"] == "Female"
    assert pd.isna(result.loc[1, "GENDER_ENG"])
    assert pd.isna(result.loc[2, "GENDER_ENG"])


def test_validation_preserves_strict_identifier_matching(
    sample_reports, sample_drugs, sample_reactions
):
    sample_drugs.loc[0, "REPORT_ID"] = " R001 "
    sample_drugs.loc[1, "REPORT_ID"] = ""

    result = validate_datasets({
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    })

    assert result["valid"] is False
    assert result["relationships"][
        "drug_rows_with_unknown_report_id"
    ] == 2
    assert result["relationships"][
        "drug_rows_with_missing_report_id"
    ] == 0


def test_validation_summary_handles_missing_primary_key(
    sample_reports, sample_drugs, sample_reactions
):
    result = validate_datasets({
        "reports": sample_reports.drop(columns=["REPORT_ID"]),
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    })

    summary = validation_summary_frame(result)
    report_row = summary.set_index("table").loc["reports"]

    assert result["valid"] is False
    assert "REPORT_ID" in report_row["missing_columns"]
    assert pd.isna(report_row["null_primary_key_count"])


# Data quality summary tests (TDD RED).

import pandas as pd
import pytest

from canada_vigilance import data_quality
from canada_vigilance.validation import validate_datasets


@pytest.fixture
def quality_datasets(sample_reports, sample_drugs, sample_reactions):
    return {
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }


def test_quality_summary_successful_validation(quality_datasets):
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["valid"] is True


def test_quality_summary_failed_validation(quality_datasets):
    quality_datasets["reports"] = (
        quality_datasets["reports"].drop(columns=["AGE_Y"])
    )
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["valid"] is False
    assert "AGE_Y" in result["tables"]["reports"]["missing_columns"]


def test_quality_summary_distinguishes_record_counts(quality_datasets):
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["tables"]["reports"]["rows"] == 2
    assert result["tables"]["report_drugs"]["rows"] == 3
    assert result["tables"]["reactions"]["rows"] == 4


def test_quality_summary_duplicate_primary_keys(quality_datasets):
    quality_datasets["reports"].loc[1, "REPORT_ID"] = "R001"
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["valid"] is False
    assert result["tables"]["reports"]["duplicate_primary_key_count"] == 1


def test_quality_summary_orphan_references(quality_datasets):
    quality_datasets["report_drugs"].loc[0, "REPORT_ID"] = "R999"
    quality_datasets["reactions"].loc[0, "REPORT_ID"] = "R998"
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["valid"] is False
    assert result["relationships"]["drug_rows_with_unknown_report_id"] == 1
    assert result["relationships"]["reaction_rows_with_unknown_report_id"] == 1


def test_quality_summary_unavailable_checks(quality_datasets):
    del quality_datasets["reactions"]
    validation = validate_datasets(quality_datasets)

    result = data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    assert result["tables"]["reactions"]["present"] is False
    assert result["tables"]["reactions"]["null_primary_key_count"] is None
    assert result["relationships"]["reaction_rows_with_unknown_report_id"] is None


def test_missing_information_counts_and_percentages():
    frame = pd.DataFrame({
        "AGE_Y": [42, None, 30, None],
        "GENDER_ENG": ["Female", "", " ", "Unknown"],
    })

    result = data_quality.summarize_missing_information(frame)
    result = result.set_index("column")

    assert result.loc["AGE_Y", "missing_count"] == 2
    assert result.loc["AGE_Y", "missing_percentage"] == 50.0
    assert result.loc["GENDER_ENG", "missing_count"] == 2
    assert result.loc["GENDER_ENG", "missing_percentage"] == 50.0


def test_missing_information_preserves_unknown_categories():
    frame = pd.DataFrame({
        "OUTCOME_ENG": ["Unknown", None, "Recovered", "Unknown"]
    })

    result = data_quality.summarize_missing_information(frame)
    result = result.set_index("column")

    assert result.loc["OUTCOME_ENG", "missing_count"] == 1
    assert result.loc["OUTCOME_ENG", "missing_percentage"] == 25.0


def test_quality_summaries_preserve_original_datasets(quality_datasets):
    originals = {
        name: frame.copy(deep=True)
        for name, frame in quality_datasets.items()
    }
    validation = validate_datasets(quality_datasets)

    data_quality.summarize_data_quality(
        quality_datasets, validation
    )

    for name, frame in quality_datasets.items():
        data_quality.summarize_missing_information(frame)
        pd.testing.assert_frame_equal(frame, originals[name])
