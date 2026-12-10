"""Dashboard integration tests."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from canada_vigilance import data_loader


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_successful_validation(
    monkeypatch, sample_reports, sample_drugs, sample_reactions
):
    datasets = {
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }

    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: datasets
    )

    app = AppTest.from_file(str(APP_PATH)).run(timeout=30)

    assert not app.exception
    assert any(
        "passed validation" in message.value
        for message in app.success
    )


def test_dashboard_failed_validation(
    monkeypatch, sample_reports, sample_drugs, sample_reactions
):
    sample_drugs.loc[0, "REPORT_ID"] = "R999"

    datasets = {
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }

    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: datasets
    )

    app = AppTest.from_file(str(APP_PATH)).run(timeout=30)

    assert not app.exception
    assert not app.success
    assert any(
        "validation checks require attention" in message.value
        for message in app.warning
    )


def test_dashboard_handles_missing_required_columns(
    monkeypatch, sample_reports, sample_drugs, sample_reactions
):
    datasets = {
        "reports": sample_reports.drop(columns=["REPORT_ID"]),
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }

    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: datasets
    )

    app = AppTest.from_file(str(APP_PATH)).run(timeout=30)

    assert any(
        "validation checks require attention" in message.value
        for message in app.warning
    )
    assert not app.exception


# Interactive dashboard integration (TDD RED).

import pytest


@pytest.fixture
def dashboard_datasets(sample_reports, sample_drugs, sample_reactions):
    return {
        "reports": sample_reports,
        "report_drugs": sample_drugs,
        "reactions": sample_reactions,
    }


@pytest.fixture
def analytics_app(monkeypatch, dashboard_datasets):
    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: dashboard_datasets
    )
    return AppTest.from_file(str(APP_PATH)).run(timeout=30)


def test_dashboard_analytical_sections(analytics_app):
    assert not analytics_app.exception

    headings = {
        element.value
        for element in list(analytics_app.header)
        + list(analytics_app.subheader)
    }

    expected = {
        "Reporting Trends",
        "Patient Demographics",
        "Seriousness and Outcomes",
        "Drug and Health Products",
        "Adverse Reactions",
    }

    assert expected.issubset(headings)


def test_dashboard_reporting_trends(analytics_app):
    assert not analytics_app.exception
    assert any(
        heading.value == "Reporting Trends"
        for heading in analytics_app.header
    )


def test_dashboard_demographic_analysis(analytics_app):
    assert not analytics_app.exception
    assert any(
        heading.value == "Patient Demographics"
        for heading in analytics_app.header
    )


def test_dashboard_seriousness_and_outcomes(analytics_app):
    assert not analytics_app.exception
    assert any(
        heading.value == "Seriousness and Outcomes"
        for heading in analytics_app.header
    )


def test_dashboard_drug_and_reaction_analysis(analytics_app):
    assert not analytics_app.exception

    headings = {heading.value for heading in analytics_app.header}

    assert "Drug and Health Products" in headings
    assert "Adverse Reactions" in headings


def test_dashboard_handles_missing_datasets(monkeypatch):
    def missing_datasets(_):
        raise FileNotFoundError("Required datasets are missing.")

    monkeypatch.setattr(
        data_loader, "load_datasets", missing_datasets
    )

    app = AppTest.from_file(str(APP_PATH)).run(timeout=30)

    assert not app.exception
    assert app.error


def test_dashboard_handles_empty_results(
    monkeypatch, dashboard_datasets
):
    empty_datasets = {
        name: frame.iloc[0:0].copy()
        for name, frame in dashboard_datasets.items()
    }

    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: empty_datasets
    )

    app = AppTest.from_file(str(APP_PATH)).run(timeout=30)

    assert not app.exception
    assert any(
        "No analytical results" in message.value
        for message in app.info
    )


def test_dashboard_preserves_unique_report_counts(analytics_app):
    assert not analytics_app.exception

    metrics = {
        metric.label: metric.value
        for metric in analytics_app.metric
    }

    assert metrics["Unique Reports"] == "2"
    assert metrics["Drug Records"] == "3"
    assert metrics["Reaction Records"] == "4"


# Analytical output verification.

@pytest.fixture
def analytical_app(monkeypatch, dashboard_datasets):
    dashboard_datasets["report_drugs"]["DRUG_PRODUCT_ID"] = [
        "P001", "P002", "P003"
    ]

    monkeypatch.setattr(
        data_loader, "load_datasets", lambda _: dashboard_datasets
    )

    return AppTest.from_file(str(APP_PATH)).run(timeout=30)


def test_dashboard_monthly_summary_values(analytical_app):
    assert not analytical_app.exception

    tables = [
        element.value
        for element in analytical_app.dataframe
        if {"REPORT_MONTH", "REPORT_COUNT"}.issubset(
            element.value.columns
        )
    ]

    assert tables
    assert dict(zip(
        tables[0]["REPORT_MONTH"],
        tables[0]["REPORT_COUNT"]
    )) == {"2024-01": 1, "2024-02": 1}


def test_dashboard_product_summary_values(analytical_app):
    assert not analytical_app.exception

    tables = [
        element.value
        for element in analytical_app.dataframe
        if {"DRUG_PRODUCT_ID", "DRUGNAME", "REPORT_COUNT"}.issubset(
            element.value.columns
        )
    ]

    assert tables
    assert dict(zip(
        tables[0]["DRUG_PRODUCT_ID"],
        tables[0]["REPORT_COUNT"]
    )) == {"P001": 1, "P002": 1, "P003": 1}


def test_dashboard_involvement_summary_values(analytical_app):
    assert not analytical_app.exception

    tables = [
        element.value
        for element in analytical_app.dataframe
        if {"DRUGINVOLV_ENG", "REPORT_COUNT"}.issubset(
            element.value.columns
        )
    ]

    assert tables
    assert dict(zip(
        tables[0]["DRUGINVOLV_ENG"],
        tables[0]["REPORT_COUNT"]
    )) == {"Suspect": 2, "Concomitant": 1}


def test_dashboard_gender_filter_updates_counts(analytical_app):
    gender_filter = next(
        widget
        for widget in analytical_app.selectbox
        if widget.label == "Gender"
    )

    gender_filter.select("Female").run(timeout=30)

    assert not analytical_app.exception

    metrics = {
        metric.label: metric.value
        for metric in analytical_app.metric
    }

    assert metrics["Unique Reports"] == "1"
    assert metrics["Drug Records"] == "2"
    assert metrics["Reaction Records"] == "3"


def test_dashboard_provides_csv_downloads(analytical_app):
    assert not analytical_app.exception
    assert analytical_app.get("download_button")

# Remaining analytical integration tests.


def get_summary_table(app, category, count="REPORT_COUNT"):
    """Find an analytical table by its expected columns."""
    tables = [
        element.value
        for element in app.dataframe
        if {category, count}.issubset(element.value.columns)
    ]

    assert tables, f"Missing analytical table: {category}"
    return tables[0]


def test_dashboard_gender_summary_values(analytical_app):
    table = get_summary_table(analytical_app, "GENDER_ENG")

    assert dict(zip(
        table["GENDER_ENG"],
        table["REPORT_COUNT"]
    )) == {"Female": 1, "Unknown": 1}


def test_dashboard_age_group_summary_values(analytical_app):
    table = get_summary_table(analytical_app, "AGE_GROUP")

    assert dict(zip(
        table["AGE_GROUP"],
        table["REPORT_COUNT"]
    )) == {"18-44": 1, "Unknown": 1}


def test_dashboard_seriousness_summary_values(analytical_app):
    table = get_summary_table(
        analytical_app, "SERIOUSNESS_CLASS"
    )

    assert dict(zip(
        table["SERIOUSNESS_CLASS"],
        table["REPORT_COUNT"]
    )) == {"Serious": 1, "Unknown": 1}


def test_dashboard_outcome_summary_values(analytical_app):
    table = get_summary_table(analytical_app, "OUTCOME_ENG")

    assert dict(zip(
        table["OUTCOME_ENG"],
        table["REPORT_COUNT"]
    )) == {"Recovered/resolved": 1, "Unknown": 1}


def test_dashboard_serious_report_share(analytical_app):
    metrics = {
        metric.label: metric.value
        for metric in analytical_app.metric
    }

    assert metrics["Serious Report Share"] == "50.0%"


def test_dashboard_preferred_term_summary_values(analytical_app):
    table = get_summary_table(
        analytical_app, "PT_NAME_ENG", "report_count"
    )

    assert dict(zip(
        table["PT_NAME_ENG"],
        table["report_count"]
    )) == {"Headache": 1, "Nausea": 1, "Rash": 1}

    assert dict(zip(
        table["PT_NAME_ENG"],
        table["reaction_count"]
    )) == {"Headache": 2, "Nausea": 1, "Rash": 1}


def test_dashboard_soc_summary_values(analytical_app):
    table = get_summary_table(
        analytical_app, "SOC_NAME_ENG", "report_count"
    )

    assert dict(zip(
        table["SOC_NAME_ENG"],
        table["report_count"]
    )) == {
        "Nervous system": 1,
        "Gastrointestinal": 1,
        "Skin": 1,
    }

    assert dict(zip(
        table["SOC_NAME_ENG"],
        table["reaction_count"]
    )) == {
        "Nervous system": 2,
        "Gastrointestinal": 1,
        "Skin": 1,
    }


def test_dashboard_preferred_term_filter(analytical_app):
    widget = next(
        item for item in analytical_app.selectbox
        if item.label == "Preferred Term"
    )
    widget.select("Headache").run(timeout=30)

    assert not analytical_app.exception

    metrics = {
        item.label: item.value
        for item in analytical_app.metric
    }

    assert metrics["Unique Reports"] == "1"
    assert metrics["Drug Records"] == "2"
    assert metrics["Reaction Records"] == "2"


def test_dashboard_system_organ_class_filter(analytical_app):
    widget = next(
        item for item in analytical_app.selectbox
        if item.label == "System Organ Class"
    )
    widget.select("Skin").run(timeout=30)

    assert not analytical_app.exception

    metrics = {
        item.label: item.value
        for item in analytical_app.metric
    }

    assert metrics["Unique Reports"] == "1"
    assert metrics["Drug Records"] == "1"
    assert metrics["Reaction Records"] == "1"


def test_dashboard_date_filter(analytical_app):
    from datetime import date

    widget = next(
        item for item in analytical_app.checkbox
        if item.label == "Filter by initial receipt date"
    )
    widget.check().run(timeout=30)

    analytical_app.date_input[0].set_value(
        (date(2024, 1, 2), date(2024, 1, 31))
    ).run(timeout=30)

    assert not analytical_app.exception

    metrics = {
        item.label: item.value
        for item in analytical_app.metric
    }

    assert metrics["Unique Reports"] == "1"
    assert metrics["Drug Records"] == "2"
    assert metrics["Reaction Records"] == "3"


def test_dashboard_combined_filters_empty_results(analytical_app):
    gender = next(
        item for item in analytical_app.selectbox
        if item.label == "Gender"
    )
    gender.select("Female").run(timeout=30)

    reaction = next(
        item for item in analytical_app.selectbox
        if item.label == "Preferred Term"
    )
    reaction.select("Rash").run(timeout=30)

    assert not analytical_app.exception

    metrics = {
        item.label: item.value
        for item in analytical_app.metric
    }

    assert metrics["Unique Reports"] == "0"
    assert metrics["Drug Records"] == "0"
    assert metrics["Reaction Records"] == "0"

    assert any(
        "No analytical results" in item.value
        for item in analytical_app.info
    )

