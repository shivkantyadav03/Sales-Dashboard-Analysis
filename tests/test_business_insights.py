from src.business_insights import answer_business_question
from src.data import load_customer_data
from src.segmentation import enrich_cluster_profiles, fit_customer_segments


def test_business_insights_are_grounded_in_expected_csv_figures():
    df = load_customer_data()
    gender = answer_business_question(df, "Which gender contributes more total purchase amount?")
    subscribers = answer_business_question(df, "How do subscribers compare with non-subscribers?")

    assert "Male contributes more" in gender.answer
    assert "$157,890.00" in gender.evidence
    assert "$75,191.00" in gender.evidence
    assert "$59.49" in subscribers.evidence
    assert "$59.87" in subscribers.evidence
    assert "causal" in subscribers.recommendation


def test_business_insights_answer_supported_questions_and_refuse_unsupported_ones():
    df = load_customer_data()

    category = answer_business_question(df, "Which product category has the highest revenue?")
    shipping = answer_business_question(df, "Which shipping type has a higher average purchase amount?")
    unsupported = answer_business_question(df, "What were sales by month?")

    assert "$" in category.evidence
    assert "$" in shipping.evidence
    assert unsupported.kind == "Unavailable"
    assert "no transaction dates" in unsupported.evidence


def test_cluster_question_uses_fitted_cluster_profile():
    df = load_customer_data()
    result = fit_customer_segments(df, n_clusters=3)
    profiles = enrich_cluster_profiles(result.profiles, result.assignments)

    insight = answer_business_question(
        df,
        "Which customer cluster has the highest average purchase amount?",
        cluster_profiles=profiles,
    )
    assert "Cluster" in insight.answer
    assert "$" in insight.evidence
