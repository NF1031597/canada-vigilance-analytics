
import pandas as pd
import pytest


@pytest.fixture
def sample_reports():
    """Provide sample report records for unit tests."""
    return pd.DataFrame({
        "REPORT_ID": pd.Series(["R001", "R002"], dtype="string"),
        "REPORT_NO": pd.Series(
            ["001234567", "009876543"], dtype="string"
        ),
        "DATINTRECEIVED": ["02-JAN-24", "15-FEB-24"],
        "DATRECEIVED": ["03-JAN-24", "16-FEB-24"],
        "GENDER_ENG": ["Female", None],
        "AGE_Y": [42, None],
        "OUTCOME_ENG": ["Recovered/resolved", None],
        "SERIOUSNESS_ENG": ["Serious", None],
    })


@pytest.fixture
def sample_drugs():
    """Provide sample drug records for unit tests."""
    return pd.DataFrame({
        "REPORT_DRUG_ID": ["D1", "D2", "D3"],
        "REPORT_ID": pd.Series(
            ["R001", "R001", "R002"], dtype="string"
        ),
        "DRUGNAME": ["Drug A", "Drug B", "Drug C"],
        "DRUGINVOLV_ENG": ["Suspect", "Concomitant", "Suspect"],
    })


@pytest.fixture
def sample_reactions():
    """Provide sample adverse reaction records for unit tests."""
    return pd.DataFrame({
        "REACTION_ID": ["X1", "X2", "X3", "X4"],
        "REPORT_ID": pd.Series(
            ["R001", "R001", "R001", "R002"], dtype="string"
        ),
        "PT_NAME_ENG": [
            "Headache", "Nausea", "Headache", "Rash"
        ],
        "SOC_NAME_ENG": [
            "Nervous system",
            "Gastrointestinal",
            "Nervous system",
            "Skin",
        ],
    })
