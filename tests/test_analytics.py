import pytest

from src.analytics import (
    calculate_kpis,
    category_distribution,
    compute_known_figures,
    csv_query_result,
    grouped_purchase_amount,
)
from src.data import load_customer_data


def test_known_dataset_figures_match_source_csv():
    df = load_customer_data()
    figures = compute_known_figures(df)

    assert figures["total_records"] == 3900
    assert figures["unique_customers"] == 3900
    assert figures["male_purchase_amount"] == 157890
    assert figures["female_purchase_amount"] == 75191
    assert figures["express_average_purchase_amount"] == pytest.approx(60.48, abs=0.01)
    assert figures["standard_average_purchase_amount"] == pytest.approx(58.46, abs=0.01)
    assert figures["subscriber_average_purchase_amount"] == pytest.approx(59.49, abs=0.01)
    assert figures["non_subscriber_average_purchase_amount"] == pytest.approx(59.87, abs=0.01)
    assert figures["subscriber_purchase_amount_share"] == pytest.approx(26.88, abs=0.01)


def test_kpis_and_grouped_summaries_use_supplied_rows():
    df = load_customer_data().head(10)

    kpis = calculate_kpis(df)
    categories = category_distribution(df)
    gender = grouped_purchase_amount(df, "gender")

    assert kpis["total_records"] == 10
    assert kpis["unique_customers"] == 10
    assert categories["customers"].sum() == 10
    assert gender["purchase_amount"].sum() == pytest.approx(df["purchase_amount"].sum())


@pytest.mark.parametrize("query_id", ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q8", "Q9", "Q10"])
def test_csv_query_fallback_returns_a_dataframe(query_id):
    result = csv_query_result(load_customer_data(), query_id)

    assert not result.empty


def test_q9_csv_result_is_counts_not_subscription_rate():
    result = csv_query_result(load_customer_data(), "Q9")

    assert "repeat_buyers" in result.columns
    assert "subscription_rate" not in result.columns
