import pandas as pd

from canada_vigilance.cleaning import clean_reports
from src.cleaning import clean_reports as legacy_clean_reports


def test_package_cleaning_matches_approved_age_rules():
    reports = pd.DataFrame({
        "AGE": [-2, 0, 42, "invalid"],
        "AGE_Y": [-2, 0, 42, "invalid"],
    })

    result = clean_reports(reports)

    assert pd.isna(result.loc[0, "AGE"])
    assert pd.isna(result.loc[0, "AGE_Y"])
    assert result.loc[1, "AGE"] == 0
    assert result.loc[2, "AGE"] == 42
    assert pd.isna(result.loc[3, "AGE"])

    pd.testing.assert_frame_equal(
        result, legacy_clean_reports(reports)
    )
