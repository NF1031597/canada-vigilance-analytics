
import pandas as pd
import pytest

from canada_vigilance.filters import filter_reports, filter_reactions


def test_filter_reports_by_gender(sample_reports):
    result = filter_reports(sample_reports, gender="Female")

    assert len(result) == 1
    assert result.iloc[0]["REPORT_ID"] == "R001"


def test_filter_reports_by_seriousness(sample_reports):
    result = filter_reports(sample_reports, seriousness="Serious")

    assert len(result) == 1
    assert result.iloc[0]["REPORT_ID"] == "R001"


def test_filter_reports_by_date_range(sample_reports):
    result = filter_reports(
        sample_reports,
        start_date="2024-01-01",
        end_date="2024-01-31",
    )

    assert len(result) == 1
    assert result.iloc[0]["REPORT_ID"] == "R001"


def test_filter_reports_without_filters_returns_all_rows(sample_reports):
    result = filter_reports(sample_reports)

    assert len(result) == len(sample_reports)


def test_filter_reactions_by_preferred_term(sample_reactions):
    result = filter_reactions(
        sample_reactions,
        preferred_term="Headache",
    )

    assert len(result) == 2
    assert set(result["PT_NAME_ENG"]) == {"Headache"}


def test_filter_reactions_by_system_organ_class(sample_reactions):
    result = filter_reactions(
        sample_reactions,
        system_organ_class="Nervous system",
    )

    assert len(result) == 2
    assert set(result["SOC_NAME_ENG"]) == {"Nervous system"}


def test_filter_reactions_by_report_ids(sample_reactions):
    result = filter_reactions(
        sample_reactions,
        report_ids=["R002"],
    )

    assert len(result) == 1
    assert set(result["REPORT_ID"]) == {"R002"}


def test_filters_do_not_modify_original_data(sample_reports):
    original = sample_reports.copy(deep=True)

    filter_reports(sample_reports, gender="Female")

    pd.testing.assert_frame_equal(sample_reports, original)


def test_filter_reports_raises_error_for_missing_column():
    reports = pd.DataFrame({"REPORT_ID": ["R001"]})

    with pytest.raises(ValueError):
        filter_reports(reports, gender="Female")
