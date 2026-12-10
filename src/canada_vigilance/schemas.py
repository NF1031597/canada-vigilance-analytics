"""Expected source columns and identifier types for the three datasets."""

EXPECTED_FILES = {
    "reports": "reports.csv",
    "report_drugs": "report_drugs.csv",
    "reactions": "reactions.csv",
}

REQUIRED_COLUMNS = {
    "reports": {
        "REPORT_ID", "REPORT_NO", "DATRECEIVED", "DATINTRECEIVED",
        "GENDER_ENG", "AGE_Y", "OUTCOME_ENG", "SERIOUSNESS_ENG",
    },
    "report_drugs": {
        "REPORT_DRUG_ID", "REPORT_ID", "DRUGNAME", "DRUGINVOLV_ENG",
    },
    "reactions": {
        "REACTION_ID", "REPORT_ID", "PT_NAME_ENG", "SOC_NAME_ENG",
    },
}

PRIMARY_KEYS = {
    "reports": "REPORT_ID",
    "report_drugs": "REPORT_DRUG_ID",
    "reactions": "REACTION_ID",
}

# IDs are identifiers, not quantities. Read them as strings to preserve leading zeros
# and to keep key types consistent across all three files.
CSV_DTYPES = {
    "reports": {"REPORT_ID": "string", "REPORT_NO": "string"},
    "report_drugs": {
        "REPORT_DRUG_ID": "string", "REPORT_ID": "string", "DRUG_PRODUCT_ID": "string"
    },
    "reactions": {"REACTION_ID": "string", "REPORT_ID": "string"},
}
