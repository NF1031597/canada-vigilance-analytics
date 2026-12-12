"""Streamlit entry point for the Canada Vigilance Analytics Tool."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from canada_vigilance.data_loader import load_datasets
from canada_vigilance.data_quality import summarize_data_quality
from canada_vigilance.demographics import (
    summarize_reports_by_sex,
    summarize_reports_by_age_group,
)
from canada_vigilance.exports import dataframe_to_csv_bytes
from canada_vigilance.filters import filter_reports, filter_reactions
from canada_vigilance.relationships import count_unique_reports
from canada_vigilance.seriousness import (
    summarize_seriousness,
    summarize_outcomes,
    serious_report_share,
)
from canada_vigilance.summaries import (
    summarize_monthly_reports,
    summarize_products,
    summarize_product_involvement,
)
from canada_vigilance.reaction_summaries import (
    summarize_preferred_terms,
    summarize_system_organ_classes,
)
from canada_vigilance.validation import (
    validate_datasets,
    validation_summary_frame,
)


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(globals().get("CLOUD_DATA_DIR", PROJECT_ROOT / "data" / "raw"))


st.set_page_config(
    page_title="Canada Vigilance Analytics",
    layout="wide",
)

st.title("Canada Vigilance Adverse Reaction Analytics")

st.caption(
    "Reporting patterns, not drug causation or incidence"
)
st.caption(
    "Independent portfolio project · Data source: Health Canada, "
    "[Canada Vigilance public data extract](https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/canada-vigilance-online-database-data-extract.html) · "
    "[Interpretation and privacy caveat](https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/medeffect-canada-caveat-privacy-statement-interpretation-data-extract-vigilance-adverse-reaction-online-database.html)"
)


# Dataset loading and validation.

try:
    datasets = load_datasets(DATA_DIR)

except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.info(
        "Prepare the public data extract as described in the README, then place the files in data/raw/: "
        "reports.csv, report_drugs.csv and reactions.csv."
    )
    st.stop()


validation = validate_datasets(datasets)
quality = summarize_data_quality(datasets, validation)

if quality["valid"]:
    st.success(
        "Dataset schema, primary keys and report "
        "relationships passed validation."
    )
else:
    st.warning(
        "One or more validation checks require attention. "
        "Review the details below."
    )


# Reusable dashboard helpers.

def select_filter(label, frame, column):
    """Create an optional categorical filter."""

    if column not in frame.columns:
        return None

    options = sorted(
        frame[column].dropna().unique().tolist()
    )

    return st.sidebar.selectbox(
        label,
        [None] + options,
        format_func=lambda value: (
            "All" if value is None else str(value)
        ),
    )


def display_summary(
    summary,
    category,
    filename,
    line=False,
    count_column="REPORT_COUNT",
):
    """Display an analytical chart, table and CSV download."""

    if summary.empty:
        st.info("No analytical results are available for this section.")
        return

    chart_summary = (
        summary.copy() if line else summary.head(20).copy()
    )

    chart_summary[category] = (
        chart_summary[category]
        .astype("string")
        .fillna("Missing classification")
    )

    count_label = (
        "Reaction records"
        if count_column == "reaction_count"
        else "Unique reports"
    )

    if line:
        chart = alt.Chart(chart_summary).mark_line(
            point=True
        ).encode(
            x=alt.X(f"{category}:O", title="Reporting month"),
            y=alt.Y(f"{count_column}:Q", title=count_label),
            tooltip=[category, count_column],
        )
    else:
        chart = alt.Chart(chart_summary).mark_bar().encode(
            x=alt.X(f"{count_column}:Q", title=count_label),
            y=alt.Y(
                f"{category}:N",
                sort=chart_summary[category].tolist(),
                title=None,
            ),
            tooltip=[category, count_column],
        ).properties(
            height=max(180, len(chart_summary) * 28)
        )

        if len(summary) > 20:
            st.caption(
                "Chart displays the first 20 categories. "
                "The table and CSV contain the complete summary."
            )

    st.altair_chart(chart, width="stretch")

    st.dataframe(
        summary,
        width="stretch",
        hide_index=True,
    )

    st.download_button(
        label=f"Download {filename.replace('_', ' ')} CSV",
        data=dataframe_to_csv_bytes(summary),
        file_name=f"{filename}.csv",
        mime="text/csv",
        key=f"download_{filename}",
    )


# Interactive dashboard filters.

st.sidebar.header("Filters")

reports = datasets["reports"]
drugs = datasets["report_drugs"]
reactions = datasets["reactions"]

gender = select_filter(
    "Gender",
    reports,
    "GENDER_ENG",
)

seriousness = select_filter(
    "Seriousness",
    reports,
    "SERIOUSNESS_ENG",
)

filtered_reports = filter_reports(
    reports,
    gender=gender,
    seriousness=seriousness,
)


# Initial report receipt date filter.

if "DATINTRECEIVED" in reports.columns:

    receipt_dates = pd.to_datetime(
        reports["DATINTRECEIVED"],
        format="%d-%b-%y",
        errors="coerce",
    )

    if receipt_dates.notna().any():

        use_period = st.sidebar.checkbox(
            "Filter by initial receipt date"
        )

        if use_period:

            period = st.sidebar.date_input(
                "Reporting period",
                value=(
                    receipt_dates.min().date(),
                    receipt_dates.max().date(),
                ),
                min_value=receipt_dates.min().date(),
                max_value=receipt_dates.max().date(),
            )

            if len(period) == 2:

                start, end = period

                selected_dates = receipt_dates.loc[
                    filtered_reports.index
                ]

                filtered_reports = filtered_reports.loc[
                    selected_dates.between(
                        pd.Timestamp(start),
                        pd.Timestamp(end),
                    )
                ].copy()

            else:
                st.sidebar.info(
                    "Select a start and end date."
                )


preferred_term = select_filter(
    "Preferred Term",
    reactions,
    "PT_NAME_ENG",
)

system_organ_class = select_filter(
    "System Organ Class",
    reactions,
    "SOC_NAME_ENG",
)


# Maintain report-level relationships across filtered tables.

if all(
    "REPORT_ID" in frame.columns
    for frame in (filtered_reports, drugs, reactions)
):

    valid_ids = (
        filtered_reports["REPORT_ID"].notna()
        & filtered_reports["REPORT_ID"]
        .astype("string")
        .str.strip()
        .ne("")
    )

    filtered_reports = filtered_reports.loc[
        valid_ids
    ].copy()

    report_ids = (
        filtered_reports["REPORT_ID"]
        .unique()
        .tolist()
    )

    filtered_reactions = filter_reactions(
        reactions,
        preferred_term=preferred_term,
        system_organ_class=system_organ_class,
        report_ids=report_ids,
    )

    if (
        preferred_term is not None
        or system_organ_class is not None
    ):

        matching_ids = set(
            filtered_reactions["REPORT_ID"].dropna()
        )

        filtered_reports = filtered_reports.loc[
            filtered_reports["REPORT_ID"].isin(
                matching_ids
            )
        ].copy()

        report_ids = [
            report_id
            for report_id in report_ids
            if report_id in matching_ids
        ]

    filtered_drugs = drugs.loc[
        drugs["REPORT_ID"].isin(report_ids)
    ].copy()

else:

    st.info(
        "Analytical results are unavailable because "
        "required report identifiers are missing."
    )

    filtered_reports = reports.iloc[0:0].copy()
    filtered_drugs = drugs.iloc[0:0].copy()
    filtered_reactions = reactions.iloc[0:0].copy()


def render_overview(filtered_reports, filtered_drugs, filtered_reactions):
    # Dashboard overview.

    st.header("Overview")

    st.caption(
        "Record counts for the selected analytical filters."
    )

    unique_reports = (
        count_unique_reports(filtered_reports)
        if "REPORT_ID" in filtered_reports.columns
        else 0
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Unique Reports",
        f"{unique_reports:,}",
    )

    col2.metric(
        "Drug Records",
        f"{len(filtered_drugs):,}",
    )

    col3.metric(
        "Reaction Records",
        f"{len(filtered_reactions):,}",
    )

    if filtered_reports.empty:
        st.info(
            "No analytical results match the selected filters."
        )


def render_reporting_trends(filtered_reports):
    # Reporting trends.

    st.header("Reporting Trends")

    if {
        "REPORT_ID",
        "DATINTRECEIVED",
    }.issubset(filtered_reports.columns):

        monthly = summarize_monthly_reports(
            filtered_reports
        )

        display_summary(
            monthly,
            "REPORT_MONTH",
            "monthly_reports",
            line=True,
        )

    else:
        st.info(
            "Required columns for reporting trends are missing."
        )


def render_demographics(filtered_reports):
    # Patient demographics.

    st.header("Patient Demographics")

    if {
        "REPORT_ID",
        "GENDER_ENG",
    }.issubset(filtered_reports.columns):

        st.subheader("Reports by sex")

        sex_summary = summarize_reports_by_sex(
            filtered_reports
        )

        display_summary(
            sex_summary,
            "GENDER_ENG",
            "reports_by_sex",
        )

    else:
        st.info("Gender information is unavailable.")


    if {
        "REPORT_ID",
        "AGE_Y",
    }.issubset(filtered_reports.columns):

        st.subheader("Reports by age group")

        age_summary = summarize_reports_by_age_group(
            filtered_reports
        )

        display_summary(
            age_summary,
            "AGE_GROUP",
            "reports_by_age_group",
        )

    else:
        st.info("Age information is unavailable.")


def render_seriousness_outcomes(filtered_reports):
    # Seriousness and outcomes.

    st.header("Seriousness and Outcomes")

    if {
        "REPORT_ID",
        "SERIOUSNESS_ENG",
    }.issubset(filtered_reports.columns):

        st.subheader("Report seriousness")

        if not filtered_reports.empty:

            st.metric(
                "Serious Report Share",
                f"{serious_report_share(filtered_reports):.1%}",
            )

            st.caption(
                "Share of filtered reports classified as serious, "
                "including unknown classifications in the denominator. "
                "This is not a measure of clinical risk."
            )

        seriousness_summary = summarize_seriousness(
            filtered_reports
        )

        display_summary(
            seriousness_summary,
            "SERIOUSNESS_CLASS",
            "report_seriousness",
        )

    else:
        st.info(
            "Seriousness information is unavailable."
        )


    if {
        "REPORT_ID",
        "OUTCOME_ENG",
    }.issubset(filtered_reports.columns):

        st.subheader("Reported outcomes")

        outcome_summary = summarize_outcomes(
            filtered_reports
        )

        display_summary(
            outcome_summary,
            "OUTCOME_ENG",
            "reported_outcomes",
        )

    else:
        st.info("Outcome information is unavailable.")


def render_drug_analysis(filtered_drugs):
    # Drug and health product analysis.

    st.header("Drug and Health Products")

    product_columns = {
        "REPORT_ID",
        "DRUG_PRODUCT_ID",
        "DRUGNAME",
        "DRUGINVOLV_ENG",
    }

    if product_columns.issubset(
        filtered_drugs.columns
    ):

        st.subheader("Product rankings")

        products = summarize_products(
            filtered_drugs
        )

        display_summary(
            products,
            "DRUGNAME",
            "product_rankings",
        )

    else:
        st.info(
            "Required columns for product rankings are missing."
        )


    if {
        "REPORT_ID",
        "DRUGINVOLV_ENG",
    }.issubset(filtered_drugs.columns):

        st.subheader("Drug involvement")

        involvement = summarize_product_involvement(
            filtered_drugs
        )

        display_summary(
            involvement,
            "DRUGINVOLV_ENG",
            "drug_involvement",
        )

        st.caption(
            "Reports may appear in multiple involvement categories."
        )

    else:
        st.info(
            "Drug involvement information is unavailable."
        )


def render_reaction_analysis(filtered_reactions):
    # Adverse reaction analysis.

    st.header("Adverse Reactions")

    st.caption(
        "Reaction records and distinct reports are counted separately. "
        "A report may contain multiple adverse reactions."
    )


    if {
        "REPORT_ID",
        "PT_NAME_ENG",
    }.issubset(filtered_reactions.columns):

        st.subheader("Preferred terms")

        preferred_terms = summarize_preferred_terms(
            filtered_reactions
        )

        display_summary(
            preferred_terms,
            "PT_NAME_ENG",
            "preferred_terms",
            count_column="reaction_count",
        )

    else:
        st.info(
            "Preferred term information is unavailable."
        )


    if {
        "REPORT_ID",
        "SOC_NAME_ENG",
    }.issubset(filtered_reactions.columns):

        st.subheader("System organ classes")

        system_organ_classes = (
            summarize_system_organ_classes(
                filtered_reactions
            )
        )

        display_summary(
            system_organ_classes,
            "SOC_NAME_ENG",
            "system_organ_classes",
            count_column="reaction_count",
        )

    else:
        st.info(
            "System organ class information is unavailable."
        )


def render_data_quality(quality):
    # Data quality and analytical limitations.

    st.header(
        "Data Quality and Analytical Limitations"
    )

    st.caption(
        "Quality indicators for the complete loaded datasets."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Reports",
        f"{quality['tables']['reports']['rows']:,}",
    )

    col2.metric(
        "Drug records",
        f"{quality['tables']['report_drugs']['rows']:,}",
    )

    col3.metric(
        "Reaction records",
        f"{quality['tables']['reactions']['rows']:,}",
    )


    st.subheader("Dataset validation")

    st.dataframe(
        validation_summary_frame(quality),
        width="stretch",
        hide_index=True,
    )


    st.subheader("Relationship validation")

    st.caption(
        "Review missing report identifiers and orphan report references. "
        "Null validation results indicate unavailable checks, "
        "not zero issues."
    )

    st.json(quality["relationships"])


    st.subheader("Missing information")

    st.caption(
        "Null, empty and whitespace-only values are counted as missing. "
        "Explicit categories such as Unknown are preserved."
    )

    dataset_labels = {
        "reports": "Reports",
        "report_drugs": "Drug records",
        "reactions": "Reaction records",
    }

    for name, missing_summary in quality[
        "missing_information"
    ].items():

        with st.expander(
            dataset_labels.get(name, name)
        ):

            st.dataframe(
                missing_summary,
                width="stretch",
                hide_index=True,
                column_config={
                    "column": "Column",
                    "missing_count": "Missing values",
                    "missing_percentage": (
                        st.column_config.NumberColumn(
                            "Missing percentage",
                            format="%.5f%%",
                        )
                    ),
                },
            )


    st.subheader("Analytical limitations")

    st.caption(
        "The analysis covers the initial receipt dates in the loaded dataset. "
        "See the README for source and preparation details."
    )

    st.warning(
        "Canada Vigilance records represent suspected adverse reactions. "
        "Reported associations do not establish drug causation, "
        "incidence rates or probabilities."
    )

    st.markdown(
        """
    - Missing information, underreporting and reporting biases
      may affect analytical results.

    - Invalid dates and negative ages may be treated as missing
      during analytical processing.

    - Report-level summaries use distinct report identifiers
      to avoid inflated counts.

    - Drug and reaction records are not equivalent to unique
      reports because one report may contain multiple records.

    - Initial report receipt dates do not necessarily represent
      the dates when adverse reactions occurred.

    - Structural validation does not establish clinical accuracy
      or confirm a causal relationship.
    """
    )

    st.caption(
        "Reporting frequencies do not establish causation, "
        "incidence rates, probabilities or comparative drug safety."
    )


# Render dashboard sections.

render_overview(filtered_reports, filtered_drugs, filtered_reactions)
render_reporting_trends(filtered_reports)
render_demographics(filtered_reports)
render_seriousness_outcomes(filtered_reports)
render_drug_analysis(filtered_drugs)
render_reaction_analysis(filtered_reactions)
render_data_quality(quality)
