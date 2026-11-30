"""Reproducible, exploratory K-Means customer-profile segmentation."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


FEATURE_COLUMNS = (
    "age",
    "purchase_amount",
    "previous_purchases",
    "purchase_frequency_days",
    "review_rating",
)
PROFILE_COLUMNS = (
    "age",
    "purchase_amount",
    "previous_purchases",
    "purchase_frequency_days",
    "review_rating",
)
RANDOM_STATE = 42


@dataclass(frozen=True)
class SegmentationResult:
    assignments: pd.DataFrame
    profiles: pd.DataFrame
    evaluations: pd.DataFrame
    selected_k: int
    selected_silhouette: float
    projection: pd.DataFrame


def _feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in FEATURE_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError("Segmentation is missing feature column(s): " + ", ".join(missing))
    features = df.loc[:, FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    valid = features.notna().all(axis=1)
    if not valid.all():
        features = features.loc[valid]
    if len(features) < 3:
        raise ValueError("At least three complete customer rows are required for clustering.")
    if (features.nunique(dropna=False) < 2).any():
        constants = features.columns[features.nunique(dropna=False) < 2].tolist()
        raise ValueError("Cannot cluster with constant feature(s): " + ", ".join(constants))
    return features


def evaluate_cluster_counts(
    df: pd.DataFrame, *, random_state: int = RANDOM_STATE
) -> pd.DataFrame:
    """Fit candidate K-Means models (k=2..6) and calculate silhouette/inertia."""
    features = _feature_matrix(df)
    scaled = StandardScaler().fit_transform(features)
    rows = []
    for k in range(2, min(6, len(features) - 1) + 1):
        model = KMeans(n_clusters=k, n_init=20, random_state=random_state)
        labels = model.fit_predict(scaled)
        rows.append(
            {
                "k": k,
                "silhouette_score": float(silhouette_score(scaled, labels)),
                "inertia": float(model.inertia_),
            }
        )
    return pd.DataFrame(rows)


def _profile_assignments(assignments: pd.DataFrame) -> pd.DataFrame:
    return (
        assignments.groupby("cluster")
        .agg(
            customer_count=("customer_id", "nunique"),
            age=("age", "mean"),
            purchase_amount=("purchase_amount", "mean"),
            previous_purchases=("previous_purchases", "mean"),
            purchase_frequency_days=("purchase_frequency_days", "mean"),
            review_rating=("review_rating", "mean"),
        )
        .reset_index()
        .sort_values("cluster")
    )


def fit_customer_segments(
    df: pd.DataFrame,
    *,
    n_clusters: int | None = None,
    random_state: int = RANDOM_STATE,
) -> SegmentationResult:
    """Fit standardized K-Means and return profiles, scores and PCA coordinates."""
    features = _feature_matrix(df)
    valid_index = features.index
    evaluations = evaluate_cluster_counts(df.loc[valid_index], random_state=random_state)
    if n_clusters is None:
        n_clusters = int(
            evaluations.sort_values(
                ["silhouette_score", "k"], ascending=[False, True]
            ).iloc[0]["k"]
        )
    if n_clusters not in evaluations["k"].tolist():
        raise ValueError(
            f"n_clusters must be one of {evaluations['k'].astype(int).tolist()}."
        )

    scaler = StandardScaler()
    scaled = scaler.fit_transform(features)
    model = KMeans(n_clusters=n_clusters, n_init=20, random_state=random_state)
    labels = model.fit_predict(scaled)

    assignments = df.loc[valid_index].copy()
    assignments["cluster"] = labels.astype(int)
    profiles = _profile_assignments(assignments)

    projection_values = PCA(n_components=2, random_state=random_state).fit_transform(scaled)
    projection = pd.DataFrame(
        {
            "customer_id": assignments["customer_id"].to_numpy(),
            "cluster": labels.astype(int),
            "pca_1": projection_values[:, 0],
            "pca_2": projection_values[:, 1],
        },
        index=assignments.index,
    )
    selected_score = float(
        evaluations.loc[evaluations["k"] == n_clusters, "silhouette_score"].iloc[0]
    )
    return SegmentationResult(
        assignments=assignments,
        profiles=profiles,
        evaluations=evaluations,
        selected_k=n_clusters,
        selected_silhouette=selected_score,
        projection=projection,
    )


def describe_cluster(profile: pd.Series, overall: pd.Series) -> tuple[str, str]:
    """Generate evidence-based descriptions/recommendations from measured profiles."""
    differences = {
        "purchase_amount": profile["purchase_amount"] - overall["purchase_amount"],
        "previous_purchases": profile["previous_purchases"] - overall["previous_purchases"],
        "purchase_frequency_days": (
            profile["purchase_frequency_days"] - overall["purchase_frequency_days"]
        ),
        "review_rating": profile["review_rating"] - overall["review_rating"],
    }
    descriptors = []
    if differences["purchase_amount"] >= 3:
        descriptors.append("above-average purchase amount")
    elif differences["purchase_amount"] <= -3:
        descriptors.append("below-average purchase amount")
    if differences["previous_purchases"] >= 2:
        descriptors.append("more previous purchases than average")
    elif differences["previous_purchases"] <= -2:
        descriptors.append("fewer previous purchases than average")
    if differences["purchase_frequency_days"] <= -5:
        descriptors.append("shorter reported purchase-frequency interval")
    elif differences["purchase_frequency_days"] >= 5:
        descriptors.append("longer reported purchase-frequency interval")
    if differences["review_rating"] >= 0.15:
        descriptors.append("above-average review rating")
    elif differences["review_rating"] <= -0.15:
        descriptors.append("below-average review rating")
    description = ", ".join(descriptors) if descriptors else "profile measures near the dataset averages"

    actions = []
    if differences["purchase_amount"] < -3:
        actions.append("test relevant product bundles or cross-sell offers")
    if differences["previous_purchases"] < -2:
        actions.append("evaluate a repeat-visit engagement message")
    if differences["purchase_frequency_days"] > 5:
        actions.append("review whether a reminder aligned to the reported interval is useful")
    if differences["review_rating"] < -0.15:
        actions.append("investigate product/service feedback before changing offers")
    recommendation = (
        "; ".join(actions)
        if actions
        else "monitor the segment and compare outcomes before changing marketing"
    )
    return description, recommendation


def label_cluster(profile: pd.Series, overall: pd.Series) -> str:
    """Create a concise label from the cluster's strongest measured differences."""
    amount_difference = profile["purchase_amount"] - overall["purchase_amount"]
    previous_difference = profile["previous_purchases"] - overall["previous_purchases"]
    frequency_difference = (
        profile["purchase_frequency_days"] - overall["purchase_frequency_days"]
    )
    rating_difference = profile["review_rating"] - overall["review_rating"]

    if amount_difference >= 3 and previous_difference >= 2:
        return "Higher-Spending Repeat Buyers"
    if amount_difference >= 3:
        return "Higher-Spending Customers"
    if amount_difference <= -3 and previous_difference <= -2:
        return "Lower-Spending Less-Experienced Buyers"
    if amount_difference <= -3:
        return "Lower-Spending Customers"
    if previous_difference >= 2:
        return "Frequent Repeat Buyers"
    if previous_difference <= -2:
        return "Fewer Previous Purchases"
    if frequency_difference >= 5:
        return "Longer Reported Purchase Interval"
    if frequency_difference <= -5:
        return "Shorter Reported Purchase Interval"
    if rating_difference >= 0.15:
        return "Higher-Rated Experience"
    if rating_difference <= -0.15:
        return "Lower-Rated Experience"
    return "Profile Near Dataset Averages"


def enrich_cluster_profiles(profiles: pd.DataFrame, assignments: pd.DataFrame) -> pd.DataFrame:
    """Add measured descriptions and cautious recommendations to profiles."""
    overall = assignments.loc[:, PROFILE_COLUMNS].mean()
    result = profiles.copy()
    text = [describe_cluster(profile, overall) for _, profile in result.iterrows()]
    result["measured_characteristics"] = [item[0] for item in text]
    result["recommendation_to_test"] = [item[1] for item in text]
    result["descriptive_label"] = [
        label_cluster(profile, overall) for _, profile in result.iterrows()
    ]
    return result
