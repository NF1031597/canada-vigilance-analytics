
import pandas as pd

from canada_vigilance.exports import dataframe_to_csv_bytes


def test_dataframe_to_csv_bytes_returns_bytes():
    dataframe = pd.DataFrame({
        "REPORT_ID": ["R001", "R002"],
        "GENDER_ENG": ["Female", "Male"],
    })

    result = dataframe_to_csv_bytes(dataframe)

    assert isinstance(result, bytes)


def test_dataframe_to_csv_bytes_contains_headers_and_data():
    dataframe = pd.DataFrame({
        "REPORT_ID": ["R001"],
        "GENDER_ENG": ["Female"],
    })

    result = dataframe_to_csv_bytes(dataframe)
    csv_content = result.decode("utf-8-sig")

    assert "REPORT_ID" in csv_content
    assert "GENDER_ENG" in csv_content
    assert "R001" in csv_content
    assert "Female" in csv_content


def test_dataframe_to_csv_bytes_does_not_export_index():
    dataframe = pd.DataFrame({
        "REPORT_ID": ["R001"],
    })

    result = dataframe_to_csv_bytes(dataframe)
    csv_content = result.decode("utf-8-sig")

    assert ",0" not in csv_content
    assert "REPORT_ID" in csv_content
