import pandas as pd

from canada_vigilance.cleaning import clean_reports


def test_clean_reports_sets_negative_age_to_missing(sample_reports):
    reports = sample_reports.copy()

    reports.loc[0, "AGE"] = -2
    reports.loc[0, "AGE_Y"] = -2

    cleaned = clean_reports(reports)

    assert pd.isna(cleaned.loc[0, "AGE"])
    assert pd.isna(cleaned.loc[0, "AGE_Y"])

def test_clean_reports_parses_dates_and_preserves_missing_values(sample_reports):
    cleaned = clean_reports(sample_reports)
    assert pd.api.types.is_datetime64_any_dtype(cleaned["DATINTRECEIVED"])
    assert pd.isna(cleaned.loc[1, "GENDER_ENG"])
    assert len(cleaned) == len(sample_reports)
    assert sample_reports.loc[0, "DATINTRECEIVED"] == "02-JAN-24"


def test_clean_reports_preserves_report_number_leading_zeroes(sample_reports):
    cleaned = clean_reports(sample_reports)
    assert cleaned.loc[0, "REPORT_NO"] == "001234567"