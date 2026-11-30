import numpy as np
import pandas as pd
import pytest

from src.data import load_customer_data
from src.segmentation import (
    FEATURE_COLUMNS,
    enrich_cluster_profiles,
    evaluate_cluster_counts,
    fit_customer_segments,
)


def test_cluster_features_exclude_identifier_and_subscription_label():
    assert "customer_id" not in FEATURE_COLUMNS
    assert "subscription_status" not in FEATURE_COLUMNS
    assert set(FEATURE_COLUMNS) == {
        "age",
        "purchase_amount",
        "previous_purchases",
        "purchase_frequency_days",
        "review_rating",
    }


def test_candidate_evaluation_and_fit_are_reproducible():
    df = load_customer_data()
    candidate_scores = evaluate_cluster_counts(df)
    first = fit_customer_segments(df, n_clusters=3)
    second = fit_customer_segments(df, n_clusters=3)

    assert candidate_scores["k"].tolist() == [2, 3, 4, 5, 6]
    assert candidate_scores["silhouette_score"].between(-1, 1).all()
    assert (candidate_scores["inertia"] > 0).all()
    assert first.selected_k == 3
    assert first.selected_silhouette == pytest.approx(
        candidate_scores.loc[candidate_scores["k"] == 3, "silhouette_score"].iloc[0]
    )
    assert first.assignments["cluster"].tolist() == second.assignments["cluster"].tolist()
    assert len(first.assignments) == len(df)
    assert first.profiles["customer_count"].sum() == len(df)
    assert np.isfinite(first.projection[["pca_1", "pca_2"]].to_numpy()).all()


def test_default_cluster_count_comes_from_candidate_silhouette_evaluation():
    df = load_customer_data()
    scores = evaluate_cluster_counts(df)
    best_k = int(
        scores.sort_values(["silhouette_score", "k"], ascending=[False, True])
        .iloc[0]["k"]
    )

    assert fit_customer_segments(df).selected_k == best_k


def test_profiles_and_recommendations_use_measured_values():
    df = load_customer_data()
    result = fit_customer_segments(df, n_clusters=3)
    profiles = enrich_cluster_profiles(result.profiles, result.assignments)

    assert "measured_characteristics" in profiles
    assert "recommendation_to_test" in profiles
    assert "descriptive_label" in profiles
    assert profiles["measured_characteristics"].str.len().gt(0).all()
    assert profiles["recommendation_to_test"].str.len().gt(0).all()
    assert profiles["descriptive_label"].str.len().gt(0).all()


def test_cluster_count_can_change_and_profiles_match_assigned_rows():
    df = load_customer_data()
    two = fit_customer_segments(df, n_clusters=2)
    four = fit_customer_segments(df, n_clusters=4)

    assert two.assignments["cluster"].nunique() == 2
    assert four.assignments["cluster"].nunique() == 4
    for _, profile in four.profiles.iterrows():
        assigned = four.assignments.loc[four.assignments["cluster"] == profile["cluster"]]
        assert profile["customer_count"] == assigned["customer_id"].nunique()
        assert profile["purchase_amount"] == pytest.approx(assigned["purchase_amount"].mean())
        assert profile["age"] == pytest.approx(assigned["age"].mean())


def test_segmentation_rejects_invalid_cluster_count():
    with pytest.raises(ValueError, match="n_clusters must be one of"):
        fit_customer_segments(load_customer_data().head(20), n_clusters=10)
