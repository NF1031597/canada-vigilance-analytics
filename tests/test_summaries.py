
import pandas as pd
import pytest

from canada_vigilance.summaries import summarize_monthly_reports


def test_monthly_summary_uses_initial_receipt_month_and_unique_reports(sample_reports):
    result = summarize_monthly_reports(sample_reports)
    counts = dict(zip(result["REPORT_MONTH"], result["REPORT_COUNT"]))
    assert counts == {"2024-01": 1, "2024-02": 1}


def test_monthly_summary_excludes_blank_report_ids():
    reports = pd.DataFrame(
        {
            "REPORT_ID": ["R001", "R001", "R002", "", "   "],
            "DATINTRECEIVED": [
                "02-JAN-24",
                "02-JAN-24",
                "15-JAN-24",
                "20-JAN-24",
                "25-JAN-24",
            ],
        }
    )

    result = summarize_monthly_reports(reports)
    counts = dict(zip(result["REPORT_MONTH"], result["REPORT_COUNT"]))

    assert counts == {"2024-01": 2}


def test_monthly_summary_handles_missing_and_invalid_dates():
    reports = pd.DataFrame(
        {
            "REPORT_ID": ["R001", "R002", "R003", "R004"],
            "DATINTRECEIVED": ["02-JAN-24", None, "invalid", ""],
        }
    )

    result = summarize_monthly_reports(reports)

    assert result["REPORT_MONTH"].tolist() == ["2024-01"]
    assert result["REPORT_COUNT"].tolist() == [1]


def test_monthly_summary_returns_chronological_order():
    reports = pd.DataFrame(
        {
            "REPORT_ID": ["R001", "R002", "R003"],
            "DATINTRECEIVED": [
                "15-JAN-25",
                "10-DEC-24",
                "02-JAN-24",
            ],
            "DATRECEIVED": [
                "20-FEB-25",
                "15-JAN-25",
                "10-MAR-24",
            ],
        }
    )

    result = summarize_monthly_reports(reports)

    assert result["REPORT_MONTH"].tolist() == [
        "2024-01",
        "2024-12",
        "2025-01",
    ]
    assert result["REPORT_COUNT"].tolist() == [1, 1, 1]


def test_monthly_summary_excludes_missing_report_ids():
    reports = pd.DataFrame(
        {
            "REPORT_ID": ["R001", None, pd.NA],
            "DATINTRECEIVED": [
                "02-JAN-24",
                "03-JAN-24",
                "04-JAN-24",
            ],
        }
    )

    result = summarize_monthly_reports(reports)

    assert result["REPORT_COUNT"].tolist() == [1]


@pytest.mark.parametrize(
    "missing_column",
    ["REPORT_ID", "DATINTRECEIVED"],
)
def test_monthly_summary_requires_expected_columns(missing_column):
    reports = pd.DataFrame(
        {
            "REPORT_ID": ["R001"],
            "DATINTRECEIVED": ["02-JAN-24"],
        }
    ).drop(columns=[missing_column])

    with pytest.raises(
        ValueError,
        match="reports must contain REPORT_ID and DATINTRECEIVED",
    ):
        summarize_monthly_reports(reports)


def test_monthly_summary_handles_empty_dataframe():
    reports = pd.DataFrame(
        columns=["REPORT_ID", "DATINTRECEIVED"]
    )

    result = summarize_monthly_reports(reports)

    assert result.empty
    assert result.columns.tolist() == [
        "REPORT_MONTH",
        "REPORT_COUNT",
    ]


def test_monthly_summary_preserves_original_dataframe(sample_reports):
    original = sample_reports.copy(deep=True)

    summarize_monthly_reports(sample_reports)

    pd.testing.assert_frame_equal(sample_reports, original)
