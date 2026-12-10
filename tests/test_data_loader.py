import pandas as pd
import pytest

from canada_vigilance.data_loader import load_csv, load_datasets


def test_load_csv_preserves_report_number_leading_zeroes(tmp_path):
    path = tmp_path / "reports.csv"
    path.write_text(
        "REPORT_ID,REPORT_NO,DATINTRECEIVED\n1,001234567,02-JAN-24\n",
        encoding="utf-8",
    )
    result = load_csv(path, "reports")
    assert str(result.loc[0, "REPORT_ID"]) == "1"
    assert result.loc[0, "REPORT_NO"] == "001234567"


def test_load_csv_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="Dataset file not found"):
        load_csv(tmp_path / "missing.csv", "reports")


def test_load_datasets_requires_all_three_csvs(tmp_path):
    with pytest.raises(FileNotFoundError, match="report_drugs.csv"):
        load_datasets(tmp_path)


def test_load_datasets_reads_three_tables(tmp_path):
    (tmp_path / "reports.csv").write_text("REPORT_ID,REPORT_NO\n1,001\n", encoding="utf-8")
    (tmp_path / "report_drugs.csv").write_text(
        "REPORT_DRUG_ID,REPORT_ID,DRUGNAME,DRUGINVOLV_ENG\nD1,1,A,Suspect\n", encoding="utf-8"
    )
    (tmp_path / "reactions.csv").write_text(
        "REACTION_ID,REPORT_ID,PT_NAME_ENG,SOC_NAME_ENG\nX1,1,Headache,Nervous\n", encoding="utf-8"
    )
    result = load_datasets(tmp_path)
    assert set(result) == {"reports", "report_drugs", "reactions"}
    assert result["reports"].loc[0, "REPORT_NO"] == "001"

# Additional unit tests for data loading.

def test_load_datasets_returns_dictionary_of_dataframes(tmp_path):
    (tmp_path / "reports.csv").write_text(
        "REPORT_ID,REPORT_NO\n001,001234567\n",
        encoding="utf-8",
    )
    (tmp_path / "report_drugs.csv").write_text(
        "REPORT_DRUG_ID,REPORT_ID,DRUG_PRODUCT_ID\n002,001,003\n",
        encoding="utf-8",
    )
    (tmp_path / "reactions.csv").write_text(
        "REACTION_ID,REPORT_ID\n004,001\n",
        encoding="utf-8",
    )

    result = load_datasets(tmp_path)

    assert isinstance(result, dict)
    assert set(result) == {"reports", "report_drugs", "reactions"}

    for frame in result.values():
        assert isinstance(frame, pd.DataFrame)
        assert len(frame) == 1


@pytest.mark.parametrize(
    "table_name,csv_content,expected_identifiers",
    [
        (
            "reports",
            "REPORT_ID,REPORT_NO\n001,001234567\n",
            {"REPORT_ID": "001", "REPORT_NO": "001234567"},
        ),
        (
            "report_drugs",
            "REPORT_DRUG_ID,REPORT_ID,DRUG_PRODUCT_ID\n002,001,003\n",
            {
                "REPORT_DRUG_ID": "002",
                "REPORT_ID": "001",
                "DRUG_PRODUCT_ID": "003",
            },
        ),
        (
            "reactions",
            "REACTION_ID,REPORT_ID\n004,001\n",
            {"REACTION_ID": "004", "REPORT_ID": "001"},
        ),
    ],
)
def test_load_csv_preserves_identifier_strings(
    tmp_path, table_name, csv_content, expected_identifiers
):
    path = tmp_path / f"{table_name}.csv"
    path.write_text(csv_content, encoding="utf-8")

    result = load_csv(path, table_name)

    for column, expected_value in expected_identifiers.items():
        assert isinstance(result[column].dtype, pd.StringDtype)
        assert isinstance(result.loc[0, column], str)
        assert result.loc[0, column] == expected_value


@pytest.mark.parametrize(
    "missing_file",
    ["reports.csv", "report_drugs.csv", "reactions.csv"],
)
def test_load_datasets_detects_each_missing_file(tmp_path, missing_file):
    files = ["reports.csv", "report_drugs.csv", "reactions.csv"]

    for filename in files:
        if filename != missing_file:
            (tmp_path / filename).touch()

    with pytest.raises(FileNotFoundError) as exc_info:
        load_datasets(tmp_path)

    message = str(exc_info.value)

    assert missing_file in message
    assert "Missing required dataset file(s)" in message

    for filename in files:
        if filename != missing_file:
            assert filename not in message


def test_load_datasets_reports_all_missing_files(tmp_path):
    with pytest.raises(FileNotFoundError) as exc_info:
        load_datasets(tmp_path)

    message = str(exc_info.value)

    assert "reports.csv" in message
    assert "report_drugs.csv" in message
    assert "reactions.csv" in message
# Additional error-handling tests for data loading.

def test_load_csv_rejects_empty_file(tmp_path):
    path = tmp_path / "reports.csv"
    path.touch()

    with pytest.raises(ValueError, match="Dataset file is empty"):
        load_csv(path, "reports")


def test_load_csv_rejects_invalid_encoding(tmp_path):
    path = tmp_path / "reports.csv"
    path.write_bytes(b"REPORT_ID,REPORT_NO\n1,\xff\xfe\n")

    with pytest.raises(ValueError, match="Could not decode"):
        load_csv(path, "reports")


def test_load_csv_rejects_unsupported_dataset(tmp_path):
    path = tmp_path / "unsupported.csv"
    path.write_text("REPORT_ID\n001\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported dataset name"):
        load_csv(path, "unsupported")
def test_load_csv_preserves_identifiers_with_header_whitespace(tmp_path):
    path = tmp_path / "reports.csv"

    path.write_text(
        "REPORT_ID, REPORT_NO\n001,001234567\n",
        encoding="utf-8",
    )

    result = load_csv(path, "reports")

    assert result.loc[0, "REPORT_ID"] == "001"
    assert result.loc[0, "REPORT_NO"] == "001234567"
    assert isinstance(result["REPORT_NO"].dtype, pd.StringDtype)