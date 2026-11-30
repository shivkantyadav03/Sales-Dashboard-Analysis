"""Local rule-based business insights grounded in computed dataset measures."""

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from .analytics import (
    category_distribution,
    grouped_purchase_amount,
    product_rating_summary,
    subscription_summary,
)


@dataclass(frozen=True)
class BusinessInsight:
    question: str
    answer: str
    evidence: str
    recommendation: str
    kind: str = "Finding"


SUGGESTED_QUESTIONS = (
    "Which product category has the highest purchase amount?",
    "Which gender contributes more total purchase amount?",
    "Which gender has a higher average purchase amount?",
    "Which shipping type has a higher average purchase amount?",
    "How do subscribers compare with non-subscribers?",
    "Which customer cluster has the highest average purchase amount?",
    "Which product has the highest average rating?",
    "What are the major findings from the dataset?",
    "What business recommendations can be derived from the analysis?",
)


def _category_top(df: pd.DataFrame) -> BusinessInsight:
    result = category_distribution(df).iloc[0]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[0],
        answer=f"{result['category']} has the largest total purchase amount in this dataset.",
        evidence=f"Total purchase amount: ${result['purchase_amount']:,.2f} across {int(result['customers']):,} unique customers.",
        recommendation="Review the category's product mix and customer profile before prioritizing it in a campaign.",
    )


def _gender_total(df: pd.DataFrame) -> BusinessInsight:
    result = grouped_purchase_amount(df, "gender").sort_values("purchase_amount", ascending=False)
    top, second = result.iloc[0], result.iloc[1]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[1],
        answer=f"{top['gender']} contributes more total purchase amount.",
        evidence=f"{top['gender']}: ${top['purchase_amount']:,.2f}; {second['gender']}: ${second['purchase_amount']:,.2f}.",
        recommendation="Consider group size as well as average spend; totals alone do not establish preference or causality.",
    )


def _gender_average(df: pd.DataFrame) -> BusinessInsight:
    result = grouped_purchase_amount(
        df, "gender", aggregation="mean", label="average_purchase_amount"
    ).sort_values("average_purchase_amount", ascending=False)
    top, second = result.iloc[0], result.iloc[1]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[2],
        answer=f"{top['gender']} has the higher average purchase amount.",
        evidence=f"{top['gender']}: ${top['average_purchase_amount']:.2f}; {second['gender']}: ${second['average_purchase_amount']:.2f}.",
        recommendation="Use this descriptive difference as a hypothesis to investigate, not as evidence that gender causes spending.",
    )


def _shipping_average(df: pd.DataFrame) -> BusinessInsight:
    result = grouped_purchase_amount(
        df, "shipping_type", aggregation="mean", label="average_purchase_amount"
    ).sort_values("average_purchase_amount", ascending=False)
    top, second = result.iloc[0], result.iloc[1]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[3],
        answer=f"{top['shipping_type']} has the highest average purchase amount among recorded shipping types.",
        evidence=f"{top['shipping_type']}: ${top['average_purchase_amount']:.2f}; next highest, {second['shipping_type']}: ${second['average_purchase_amount']:.2f}.",
        recommendation="Compare service cost and customer context before changing shipping offers; neither is present in this dataset.",
    )


def _subscriptions(df: pd.DataFrame) -> BusinessInsight:
    result = subscription_summary(df).set_index("subscription_status")
    yes, no = result.loc["Yes"], result.loc["No"]
    total = float(result["total_purchase_amount"].sum())
    share = float(yes["total_purchase_amount"] / total * 100) if total else 0.0
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[4],
        answer="Recorded subscribers and non-subscribers have similar average purchase amounts; subscribers do not spend more on average in this dataset.",
        evidence=(
            f"Subscriber average: ${yes['average_purchase_amount']:.2f} (n={int(yes['customers']):,}); "
            f"non-subscriber average: ${no['average_purchase_amount']:.2f} (n={int(no['customers']):,}). "
            f"Subscriber share of total purchase amount: {share:.2f}%."
        ),
        recommendation="Evaluate subscription value with longitudinal retention, benefits, and service-cost data; this snapshot cannot estimate causal subscription impact.",
    )


def _top_product_rating(df: pd.DataFrame) -> BusinessInsight:
    result = product_rating_summary(df).iloc[0]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[5],
        answer=f"{result['item_purchased']} has the highest average review rating.",
        evidence=f"Average rating: {result['average_review_rating']:.2f} based on {int(result['rating_count']):,} available/imputed ratings.",
        recommendation="Review rating volume and missing-rating treatment before using a small difference to change product placement.",
    )


def _major_findings(df: pd.DataFrame) -> BusinessInsight:
    category = category_distribution(df).iloc[0]
    gender = grouped_purchase_amount(df, "gender").sort_values("purchase_amount", ascending=False)
    subscriptions = subscription_summary(df).set_index("subscription_status")
    shipping = grouped_purchase_amount(
        df, "shipping_type", aggregation="mean", label="average_purchase_amount"
    ).sort_values("average_purchase_amount", ascending=False)
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[6],
        answer=(
            f"{category['category']} leads total purchase amount by category; "
            f"{gender.iloc[0]['gender']} contributes the larger gender total; "
            f"the highest average amount is for {shipping.iloc[0]['shipping_type']} shipping."
        ),
        evidence=(
            f"{category['category']}: ${category['purchase_amount']:,.2f}; "
            f"{gender.iloc[0]['gender']}: ${gender.iloc[0]['purchase_amount']:,.2f}; "
            f"subscriber average: ${subscriptions.loc['Yes', 'average_purchase_amount']:.2f}; "
            f"non-subscriber average: ${subscriptions.loc['No', 'average_purchase_amount']:.2f}."
        ),
        recommendation="Use these comparisons to frame follow-up analyses; the dataset is a customer-level snapshot without dates, costs, or channels.",
    )


def _recommendations(df: pd.DataFrame) -> BusinessInsight:
    category = category_distribution(df).iloc[0]
    ratings = product_rating_summary(df).iloc[0]
    return BusinessInsight(
        question=SUGGESTED_QUESTIONS[7],
        answer="Treat recommendations as testable ideas based on observed associations, not causal conclusions.",
        evidence=(
            f"{category['category']} has the highest recorded category purchase amount "
            f"(${category['purchase_amount']:,.2f}); {ratings['item_purchased']} has the highest "
            f"average rating ({ratings['average_review_rating']:.2f})."
        ),
        recommendation=(
            "Test category-specific merchandising, evaluate product feedback, and compare outcomes "
            "with future dated data. Do not infer profit, retention lift, or campaign impact from this snapshot."
        ),
        kind="Recommendation",
    )


_INTENTS: tuple[
    tuple[tuple[tuple[str, ...], ...], Callable[[pd.DataFrame], BusinessInsight]], ...
] = (
    ((("category",),), _category_top),
    ((("gender", "total"), ("gender", "revenue"), ("gender", "contribute")), _gender_total),
    ((("gender", "average"),), _gender_average),
    ((("shipping", "average"),), _shipping_average),
    ((("subscriber",), ("subscription",)), _subscriptions),
    ((("highest", "rating"), ("top", "rated")), _top_product_rating),
    ((("major", "finding"),), _major_findings),
    ((("recommend",),), _recommendations),
)


def answer_business_question(
    df: pd.DataFrame,
    question: str,
    *,
    cluster_profiles: pd.DataFrame | None = None,
) -> BusinessInsight:
    """Answer a supported question using deterministic local calculations."""
    normalized = " ".join(question.casefold().strip().split())
    if not normalized:
        return BusinessInsight(
            question=question,
            answer="Enter a question about the available customer and purchase data.",
            evidence="",
            recommendation="",
            kind="Help",
        )

    if "cluster" in normalized:
        if cluster_profiles is None or cluster_profiles.empty:
            return BusinessInsight(
                question=question,
                answer="Cluster comparisons are available after running customer segmentation.",
                evidence="No cluster profiles were provided.",
                recommendation="Open AI Customer Segmentation and fit the K-Means model first.",
                kind="Unavailable",
            )
        profile = cluster_profiles.sort_values("purchase_amount", ascending=False).iloc[0]
        return BusinessInsight(
            question=question,
            answer=f"Cluster {int(profile['cluster'])} has the highest average purchase amount.",
            evidence=f"Average: ${profile['purchase_amount']:.2f} across {int(profile['customer_count']):,} customers.",
            recommendation="Use this measured segment profile to propose a test; clustering is exploratory and does not establish cause.",
        )

    for alternatives, handler in _INTENTS:
        if any(all(term in normalized for term in terms) for terms in alternatives):
            return handler(df)

    return BusinessInsight(
        question=question,
        answer="I cannot reliably answer that from the available dataset fields.",
        evidence="The data has no transaction dates, sales channels, costs, or profit margins.",
        recommendation="Ask about purchase amount, category, gender, shipping, subscription status, product ratings, or run segmentation for cluster comparisons.",
        kind="Unavailable",
    )
