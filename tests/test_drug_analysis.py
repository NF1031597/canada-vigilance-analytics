import pandas as pd
import pytest

from canada_vigilance import summaries


@pytest.fixture
def drug_records():
    records = [
        ("R001", "001", "Alpha", "Suspect"),
        ("R001", "001", " alpha ", "Suspect"),
        ("R002", "001", "Zeta", "Concomitant"),
        ("R002", "002", "Alpha", "Suspect"),
        ("R003", "002", "ALPHA", "Concomitant"),
        ("R003", "003", None, "Suspect"),
        ("R004", None, " alpha ", None),
        ("R004", "", "ALPHA", "Unexpected"),
        ("R005", None, None, "Suspect"),
        ("R006", "004", "Beta", "Other"),
        ("R007", "005", "Beta", "Vaccine given on same day"),
        ("R008", "004", " beta ", "   "),
        ("", "009", "Ghost", "Suspect"),
        (None, "009", "Ghost", "Suspect"),
        ("R001", "001", "ALPHA", " concomitant "),
    ]

    return pd.DataFrame(
        records,
        columns=[
            "REPORT_ID",
            "DRUG_PRODUCT_ID",
            "DRUGNAME",
            "DRUGINVOLV_ENG",
        ],
    )


def test_unique_reports_per_product(drug_records):
    result = summaries.summarize_products(drug_records)
    known = result.dropna(subset=["DRUG_PRODUCT_ID"])

    counts = known.set_index("DRUG_PRODUCT_ID")["REPORT_COUNT"]

    assert counts["001"] == 2
    assert counts["002"] == 2
    assert counts["004"] == 2


def test_repeated_associations_do_not_inflate_counts(drug_records):
    original = summaries.summarize_products(drug_records)

    repeated = pd.concat(
        [drug_records, drug_records],
        ignore_index=True,
    )

    result = summaries.summarize_products(repeated)

    pd.testing.assert_frame_equal(original, result)


def test_reports_can_contain_multiple_products(drug_records):
    subset = drug_records.loc[
        drug_records["REPORT_ID"].eq("R002")
    ]

    result = summaries.summarize_products(subset)

    assert set(result["DRUG_PRODUCT_ID"]) == {"001", "002"}
    assert result["REPORT_COUNT"].tolist() == [1, 1]


def test_product_ids_with_same_name_remain_separate(drug_records):
    result = summaries.summarize_products(drug_records)

    alpha = result.loc[result["DRUGNAME"].eq("ALPHA")]
    known = alpha.dropna(subset=["DRUG_PRODUCT_ID"])

    assert set(known["DRUG_PRODUCT_ID"]) == {"001", "002"}


def test_multiple_names_for_same_product(drug_records):
    result = summaries.summarize_products(drug_records)

    product = result.loc[result["DRUG_PRODUCT_ID"].eq("001")]

    assert len(product) == 1
    assert product.iloc[0]["DRUGNAME"] == "ALPHA"


def test_missing_product_information(drug_records):
    result = summaries.summarize_products(drug_records)

    fallback = result.loc[result["DRUG_PRODUCT_ID"].isna()]

    assert len(fallback) == 1
    assert fallback.iloc[0]["DRUGNAME"] == "ALPHA"
    assert fallback.iloc[0]["REPORT_COUNT"] == 1

    unnamed = result.loc[result["DRUG_PRODUCT_ID"].eq("003")]

    assert unnamed.iloc[0]["DRUGNAME"] == "003"
    assert unnamed.iloc[0]["REPORT_COUNT"] == 1


def test_missing_report_identifiers_are_excluded(drug_records):
    result = summaries.summarize_products(drug_records)

    assert "009" not in result["DRUG_PRODUCT_ID"].dropna().tolist()


def test_product_involvement_summary(drug_records):
    result = summaries.summarize_product_involvement(drug_records)

    counts = dict(zip(
        result["DRUGINVOLV_ENG"],
        result["REPORT_COUNT"],
    ))

    assert counts == {
        "Suspect": 4,
        "Concomitant": 3,
        "Missing": 2,
        "Unknown": 2,
        "Vaccine given on same day": 1,
    }


@pytest.mark.parametrize(
    "category,expected",
    [
        ("Suspect", {"001": 1, "002": 1, "003": 1}),
        ("Concomitant", {"001": 2, "002": 1}),
    ],
)
def test_product_rankings_by_involvement(
    drug_records, category, expected
):
    result = summaries.summarize_products(
        drug_records,
        involvement=category,
    )

    counts = dict(zip(
        result["DRUG_PRODUCT_ID"],
        result["REPORT_COUNT"],
    ))

    assert counts == expected


def test_product_ranking_order_is_deterministic(drug_records):
    result = summaries.summarize_products(drug_records)

    assert result["REPORT_COUNT"].tolist() == [2, 2, 2, 1, 1, 1]

    known = result.dropna(subset=["DRUG_PRODUCT_ID"])

    assert known["DRUG_PRODUCT_ID"].tolist() == [
        "001", "002", "004", "003", "005"
    ]

    shuffled = drug_records.sample(frac=1, random_state=42)

    pd.testing.assert_frame_equal(
        result,
        summaries.summarize_products(shuffled),
    )


def test_empty_drug_dataset(drug_records):
    empty = drug_records.iloc[:0]

    products = summaries.summarize_products(empty)
    involvement = summaries.summarize_product_involvement(empty)

    assert products.empty
    assert involvement.empty

    assert products.columns.tolist() == [
        "DRUG_PRODUCT_ID",
        "DRUGNAME",
        "REPORT_COUNT",
    ]

    assert involvement.columns.tolist() == [
        "DRUGINVOLV_ENG",
        "REPORT_COUNT",
    ]


def test_analysis_preserves_original_dataframe(drug_records):
    original = drug_records.copy(deep=True)

    summaries.summarize_products(drug_records)
    summaries.summarize_product_involvement(drug_records)

    pd.testing.assert_frame_equal(drug_records, original)


def test_invalid_involvement_filter(drug_records):
    with pytest.raises(
        ValueError,
        match="Unsupported involvement category",
    ):
        summaries.summarize_products(
            drug_records, involvement="Invalid category"
        )


def test_involvement_filter_is_case_insensitive(drug_records):
    expected = summaries.summarize_products(
        drug_records, involvement="Suspect"
    )

    result = summaries.summarize_products(
        drug_records, involvement="  sUsPeCt "
    )

    pd.testing.assert_frame_equal(result, expected)


def test_filter_with_no_matching_products(drug_records):
    subset = drug_records.loc[
        drug_records["REPORT_ID"].eq("R001")
    ]

    result = summaries.summarize_products(
        subset, involvement="Vaccine given on same day"
    )

    assert result.empty


def test_unidentified_products_still_count_in_involvement(
    drug_records,
):
    subset = drug_records.loc[
        drug_records["REPORT_ID"].eq("R005")
    ]

    products = summaries.summarize_products(subset)
    involvement = summaries.summarize_product_involvement(subset)

    assert products.empty
    assert involvement["REPORT_COUNT"].tolist() == [1]
