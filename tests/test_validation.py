import pandas as pd
import pytest

from canada_vigilance.validation import validate_datasets


@pytest.fixture
def datasets(sample_reports, sample_drugs, sample_reactions):
    return {
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }


def test_valid_datasets(datasets):
    originals = {
        name: frame.copy(deep=True)
        for name, frame in datasets.items()
    }

    result = validate_datasets(datasets)

    assert result["valid"] is True

    for name, frame in datasets.items():
        pd.testing.assert_frame_equal(frame, originals[name])


def test_missing_required_dataset(datasets):
    del datasets["reactions"]

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert result["tables"]["reactions"]["present"] is False


@pytest.mark.parametrize(
    "table,column",
    [
        ("reports", "AGE_Y"),
        ("report_drugs", "DRUGNAME"),
        ("reactions", "PT_NAME_ENG"),
    ],
)
def test_missing_required_column(datasets, table, column):
    datasets[table] = datasets[table].drop(columns=[column])

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert column in result["tables"][table]["missing_columns"]


@pytest.mark.parametrize(
    "table,key",
    [
        ("reports", "REPORT_ID"),
        ("report_drugs", "REPORT_DRUG_ID"),
        ("reactions", "REACTION_ID"),
    ],
)
def test_missing_primary_key(datasets, table, key):
    datasets[table].loc[0, key] = pd.NA

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert result["tables"][table]["null_primary_key_count"] == 1


@pytest.mark.parametrize(
    "table,key",
    [
        ("reports", "REPORT_ID"),
        ("report_drugs", "REPORT_DRUG_ID"),
        ("reactions", "REACTION_ID"),
    ],
)
def test_duplicate_primary_key(datasets, table, key):
    datasets[table].loc[1, key] = datasets[table].loc[0, key]

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert result["tables"][table]["duplicate_primary_key_count"] == 1


@pytest.mark.parametrize(
    "table,output_key",
    [
        ("report_drugs", "drug_rows_with_unknown_report_id"),
        ("reactions", "reaction_rows_with_unknown_report_id"),
    ],
)
def test_orphan_foreign_key(datasets, table, output_key):
    datasets[table].loc[0, "REPORT_ID"] = "UNKNOWN"

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert result["relationships"][output_key] == 1


@pytest.mark.parametrize(
    "table,output_key",
    [
        ("report_drugs", "drug_rows_with_missing_report_id"),
        ("reactions", "reaction_rows_with_missing_report_id"),
    ],
)
def test_missing_foreign_key(datasets, table, output_key):
    datasets[table].loc[0, "REPORT_ID"] = pd.NA

    result = validate_datasets(datasets)

    assert result["valid"] is False
    assert result["relationships"][output_key] == 1
