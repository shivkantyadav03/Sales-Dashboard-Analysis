"""Reusable descriptive analytics for the customer shopping dataset."""

from collections.abc import Mapping

import pandas as pd


def calculate_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Return descriptive KPIs with explicit purchase-amount terminology."""
    required = {"customer_id", "purchase_amount", "review_rating", "subscription_status", "discount_applied"}
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError("KPI input is missing required column(s): " + ", ".join(missing))

    amount = pd.to_numeric(df["purchase_amount"], errors="raise")
    rating = pd.to_numeric(df["review_rating"], errors="coerce")
    discount = df["discount_applied"].astype(str).str.strip().str.casefold().eq("yes")
    subscriptions = df["subscription_status"].astype(str).str.strip().str.casefold()
    total_amount = float(amount.sum())

    return {
        "total_records": int(len(df)),
        "unique_customers": int(df["customer_id"].nunique()),
        "total_purchase_amount": total_amount,
        "average_purchase_amount": float(amount.mean()) if len(df) else 0.0,
        "average_review_rating": float(rating.mean()) if rating.notna().any() else 0.0,
        "subscriber_count": int(subscriptions.eq("yes").sum()),
        "non_subscriber_count": int(subscriptions.eq("no").sum()),
        "discount_usage_count": int(discount.sum()),
        "discount_usage_rate": float(discount.mean() * 100) if len(df) else 0.0,
        "subscriber_purchase_amount": float(amount[subscriptions.eq("yes")].sum()),
        "subscriber_purchase_amount_share": (
            float(amount[subscriptions.eq("yes")].sum() / total_amount * 100)
            if total_amount
            else 0.0
        ),
    }


def grouped_purchase_amount(
    df: pd.DataFrame,
    dimension: str,
    *,
    aggregation: str = "sum",
    label: str = "purchase_amount",
) -> pd.DataFrame:
    """Group purchase amount by a dataset dimension."""
    if dimension not in df.columns or "purchase_amount" not in df.columns:
        raise ValueError(f"Cannot group purchase amount by missing column: {dimension}")
    if aggregation not in {"sum", "mean", "count"}:
        raise ValueError("aggregation must be one of: sum, mean, count")
    result = (
        df.groupby(dimension, dropna=False, observed=False)["purchase_amount"]
        .agg(aggregation)
        .reset_index()
    )
    return result.rename(columns={"purchase_amount": label})


def category_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Return transaction count and purchase amount totals by category."""
    required = {"category", "purchase_amount"}
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError("Category summary is missing column(s): " + ", ".join(missing))
    return (
        df.groupby("category", dropna=False)
        .agg(customers=("customer_id", "nunique"), purchase_amount=("purchase_amount", "sum"))
        .reset_index()
        .sort_values("purchase_amount", ascending=False)
    )


def product_rating_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Return observed/imputed average rating and response count by product."""
    required = {"item_purchased", "review_rating"}
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError("Product rating summary is missing column(s): " + ", ".join(missing))
    return (
        df.groupby("item_purchased", dropna=False)
        .agg(average_review_rating=("review_rating", "mean"), rating_count=("review_rating", "count"))
        .reset_index()
        .sort_values(["average_review_rating", "item_purchased"], ascending=[False, True])
    )


def subscription_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compare subscriber and non-subscriber counts, amount and average."""
    required = {"subscription_status", "customer_id", "purchase_amount"}
    missing = sorted(required.difference(df.columns))
    if missing:
        raise ValueError("Subscription summary is missing column(s): " + ", ".join(missing))
    return (
        df.groupby("subscription_status", dropna=False)
        .agg(
            customers=("customer_id", "nunique"),
            total_purchase_amount=("purchase_amount", "sum"),
            average_purchase_amount=("purchase_amount", "mean"),
        )
        .reset_index()
    )


def compute_known_figures(df: pd.DataFrame) -> Mapping[str, float | int]:
    """Return the raw-data reference values used by tests and documentation."""
    kpis = calculate_kpis(df)
    gender_amount = grouped_purchase_amount(df, "gender").set_index("gender")["purchase_amount"]
    shipping_average = grouped_purchase_amount(
        df, "shipping_type", aggregation="mean", label="average_purchase_amount"
    ).set_index("shipping_type")["average_purchase_amount"]
    subscription = subscription_summary(df).set_index("subscription_status")
    return {
        **kpis,
        "male_purchase_amount": float(gender_amount["Male"]),
        "female_purchase_amount": float(gender_amount["Female"]),
        "express_average_purchase_amount": float(shipping_average["Express"]),
        "standard_average_purchase_amount": float(shipping_average["Standard"]),
        "subscriber_average_purchase_amount": float(
            subscription.loc["Yes", "average_purchase_amount"]
        ),
        "non_subscriber_average_purchase_amount": float(
            subscription.loc["No", "average_purchase_amount"]
        ),
    }


def csv_query_result(df: pd.DataFrame, query_id: str) -> pd.DataFrame:
    """Compute a local CSV equivalent for each approved SQL query."""
    if query_id == "Q1":
        return grouped_purchase_amount(df, "gender").rename(
            columns={"purchase_amount": "revenue"}
        )
    if query_id == "Q2":
        threshold = float(df["purchase_amount"].mean())
        return df.loc[
            df["discount_applied"].eq("Yes") & df["purchase_amount"].ge(threshold),
            ["customer_id", "purchase_amount"],
        ].copy()
    if query_id == "Q3":
        return product_rating_summary(df).head(5).rename(
            columns={"average_review_rating": "Average Product Rating"}
        )
    if query_id == "Q4":
        return grouped_purchase_amount(
            df.loc[df["shipping_type"].isin(["Standard", "Express"])],
            "shipping_type",
            aggregation="mean",
            label="average_purchase_amount",
        )
    if query_id == "Q5":
        return subscription_summary(df).rename(
            columns={
                "customers": "total_customers",
                "average_purchase_amount": "avg_spend",
                "total_purchase_amount": "total_revenue",
            }
        )
    if query_id == "Q6":
        return (
            df.assign(discount_yes=df["discount_applied"].eq("Yes"))
            .groupby("item_purchased")
            .agg(discount_rate=("discount_yes", "mean"))
            .assign(discount_rate=lambda result: result["discount_rate"] * 100)
            .reset_index()
            .sort_values("discount_rate", ascending=False)
            .head(5)
        )
    if query_id == "Q8":
        counts = (
            df.groupby(["category", "item_purchased"])
            .agg(total_orders=("customer_id", "count"))
            .reset_index()
        )
        counts["item_rank"] = counts.groupby("category")["total_orders"].rank(
            method="first", ascending=False
        ).astype(int)
        return counts.loc[counts["item_rank"].le(3), ["item_rank", "category", "item_purchased", "total_orders"]]
    if query_id == "Q9":
        return (
            df.loc[df["previous_purchases"].gt(5)]
            .groupby("subscription_status")
            .agg(repeat_buyers=("customer_id", "nunique"))
            .reset_index()
        )
    if query_id == "Q10":
        return grouped_purchase_amount(
            df, "age_group", label="total_revenue"
        ).sort_values("total_revenue", ascending=False)
    raise ValueError(f"{query_id!r} is not an approved CSV query.")
