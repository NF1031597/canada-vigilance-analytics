# Canada Vigilance Analytics

An interactive Python and Streamlit application for exploring suspected adverse reaction **reporting patterns** in Health Canada's Canada Vigilance database. A collaborative project, prepared as a separate professional portfolio edition.

**Python 3.12 · Pandas · Streamlit · Altair · Pytest · GitHub Actions**

[**Launch the live interactive dashboard**](https://canada-vigilance-analytics.streamlit.app)

## Validated public-data snapshot

| Metric | Count |
| --- | ---: |
| Unique reports | 150,990 |
| Associated drug records | 858,051 |
| Reaction records | 633,062 |
| Total records across the three tables | 1,642,103 |
| Reporting months | 24 of 24 |

Source release: `cvponline_extract_20260831.zip` (August 31, 2026). Initial receipt dates span January 1, 2024 through December 31, 2025. The local dashboard passed structural validation and was exercised with combined filters. These are report and record counts, not numbers of individual patients or confirmed adverse drug reactions. Future extracts may produce different counts.

![Unfiltered dashboard with monthly reporting trends](docs/images/dashboard-overview.png)

![Dashboard filtered by female gender, serious reports and vascular disorders](docs/images/dashboard-filters.png)

## What it does

- Validates dataset schemas, primary keys and report relationships before analysis.
- Explores monthly reporting trends, patient demographics, seriousness and reported outcomes.
- Ranks health products by distinct associated report identifiers and summarizes product involvement.
- Summarizes reported reactions by preferred term and system organ class.
- Provides report-linked filters, interactive visualizations, CSV exports and data quality indicators.

## Architecture

```text
Public Health Canada extract
  -> scripts/prepare_data.py
  -> reports / report_drugs / reactions (local CSVs)
  -> schema validation and cleaning
  -> independent report-level aggregations
  -> Streamlit dashboard and CSV summaries
```

| Component | Responsibility |
| --- | --- |
| `src/canada_vigilance/data_loader.py`, `schemas.py` | Identifier-safe ingestion and schemas |
| `validation.py`, `cleaning.py`, `data_quality.py` | Structural validation and reusable cleaning utilities |
| `relationships.py` | Report-level relationships and aggregation |
| `summaries.py` | Monthly reports, product rankings and involvement |
| `demographics.py`, `seriousness.py`, `reaction_summaries.py` | Analytical summaries |
| `filters.py`, `exports.py` | Report-linked filters and CSV export |
| `app.py` | Interactive presentation |
| `tests/`, `.github/workflows/ci.yml` | Automated regression tests and CI |

A report may have multiple associated products and reactions. Joining both child tables directly and counting rows can inflate reporting counts. The application distinguishes report IDs from child records and aggregates at the intended grain. Distinct report IDs are not necessarily distinct clinical events or patients.

## Quick start

Python 3.12 is recommended and used in CI. From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest --cov=src/canada_vigilance --cov-report=term-missing
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell instead. Tests use synthetic fixtures, not the public extract.

### Prepare public data

1. Read the [Health Canada caveat and privacy statement](https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/medeffect-canada-caveat-privacy-statement-interpretation-data-extract-vigilance-adverse-reaction-online-database.html).
2. Download the ZIP from the [official data extract page](https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/canada-vigilance-online-database-data-extract.html). Save it locally outside the repository or in ignored `data/downloads/`.
3. Convert the original dollar-delimited text files using the published [data structure](https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada/adverse-reaction-database/canada-vigilance-adverse-reaction-online-database-data-structures.html):

The download may contain a second ZIP rather than the text files directly. Inspect the outer archive first:

```bash
unzip -l ~/Downloads/extract_extrait.zip
```

For the August 31, 2026 release, the nested member was `extract_extrait.zip/cvponline_extract_20260831.zip`. If the member name differs in a newer release, use the exact name from the listing. For this release:

```bash
unzip -p ~/Downloads/extract_extrait.zip \
  'extract_extrait.zip/cvponline_extract_20260831.zip' \
  > ~/Downloads/cvponline_extract_20260831.zip
unzip -tq ~/Downloads/cvponline_extract_20260831.zip
python scripts/prepare_data.py ~/Downloads/cvponline_extract_20260831.zip --start 2024-01-01 --end 2025-12-31
python -m streamlit run app.py
```

If the archive already contains `Reports.txt`, `Report_Drug.txt` and `Reactions.txt`, pass that archive directly to the converter instead. Verify that all 24 months are present before using the default two-year analysis window.

Open `http://localhost:8501`. The script retains the fields used by the application, preserves identifiers as text, selects reports by initial receipt date, and retains associated drug and reaction records. It maps Yes/No seriousness labels to Serious/Not Serious, normalizes dates and records the archive SHA-256, selected dates and output counts in local `data/raw/provenance.json`. It refuses to overwrite existing prepared data. If the archive uses another encoding, specify the verified encoding with `--encoding`. If the source layout changes, inspect the official schema before adapting the converter. Raw extracts and generated CSVs are not included in this repository.

The 2024–2025 window is a default, not a claim that any current extract reproduces earlier counts. A live dashboard requires prepared public data. The converter was exercised against the August 31, 2026 public extract. It first uses strict parsing and can recover certain malformed quote records when the expected field structure is preserved; unrecoverable records stop conversion. Recovery counts are recorded in the provenance file. Review the provenance and validate new releases before relying on the results.

## Development and verification

The portfolio edition standardizes package imports, measures statement coverage by source directory, and includes regression tests for the public-data conversion pipeline. The complete suite can be reproduced using the command in Quick start. GitHub Actions runs the tests on Python 3.12 without needing the full data extract.

The local portfolio dashboard was validated using the public snapshot described above. The displayed screenshots were captured locally. The hosted demonstration is available on [Streamlit Community Cloud](https://canada-vigilance-analytics.streamlit.app).

## Contributors

Originally developed collaboratively by:

- **Santiago Hernandez Riano** — data loading, reporting trends, dashboard integration and data quality information.
- **Daniel Olmedo Zapata Gaibor** — identifier preservation, schema and relationship validation, drug and health product analysis, and substantial refactoring of shared data processing logic.
- **Yovanni Rojas Cardona** — report cleaning, reaction analysis, filters and CSV export.
- **Lisandro Daniel Rios Moya** — report relationships, demographics, seriousness and outcomes.

Acknowledgment: Dr. William Pourmajidi for the initial technical foundation and guidance. This independent portfolio edition is not an official Health Canada or university product.

### Daniel's engineering contributions

- Preserved identifiers including leading zeros during ingestion.
- Extended schema, primary-key and foreign-key validation using test-driven development.
- Consolidated duplicate cleaning logic and extracted reusable data quality utilities.
- Implemented unique-report product rankings and involvement summaries with regression and independent aggregation checks.
- Participated in peer review and continuous integration across two Agile iterations.

## Data attribution and limitations

Source: Health Canada, [Canada Vigilance Adverse Reaction Online Database](https://open.canada.ca/data/en/dataset/9cbaef00-b52c-4a70-9fed-d9aa8263ab74), under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada), subject to its terms and applicable third-party rights. See the linked official caveat before using the data.

Reports are suspected associations, not established causal relationships. Counts do not establish incidence, probabilities or comparative product safety. Reporting bias, incomplete information, duplicate case reports and unknown exposure denominators limit interpretation. Product rankings describe reporting frequency only. This application is intended for exploratory analytics, not clinical decision-making. Do not use the data to identify individuals or link records to identifiable information; see the official privacy caveat.

## Code rights

No new open-source license is asserted for the collaborative source code in this edition. Publication permissions do not automatically grant third parties redistribution or modification rights. The data licence is separate from the software rights.
