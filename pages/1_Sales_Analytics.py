"""Interactive descriptive sales and customer analytics."""

import plotly.express as px
import streamlit as st

from src.analytics import (
    calculate_kpis,
    category_distribution,
    grouped_purchase_amount,
    product_rating_summary,
    subscription_summary,
)
from src.ui import configure_page, load_page_data, section_heading


configure_page("Sales Analytics")
df, _engine, _source_name = load_page_data()
section_heading("Sales Analytics Dashboard")

with st.expander("Filter the dataset", expanded=True):
    a, b, c = st.columns(3)
    selected_categories = a.multiselect("Category", sorted(df["category"].dropna().unique()))
    selected_genders = b.multiselect("Gender", sorted(df["gender"].dropna().unique()))
    selected_seasons = c.multiselect("Season", sorted(df["season"].dropna().unique()))

filtered = df.copy()
if selected_categories:
    filtered = filtered.loc[filtered["category"].isin(selected_categories)]
if selected_genders:
    filtered = filtered.loc[filtered["gender"].isin(selected_genders)]
if selected_seasons:
    filtered = filtered.loc[filtered["season"].isin(selected_seasons)]
if filtered.empty:
    st.warning("No rows match the selected filters.")
    st.stop()

kpis = calculate_kpis(filtered)
cols = st.columns(5)
cols[0].metric("Records", f"{kpis['total_records']:,}")
cols[1].metric("Purchase amount", f"${kpis['total_purchase_amount']:,.0f}")
cols[2].metric("Average purchase", f"${kpis['average_purchase_amount']:.2f}")
cols[3].metric("Discount usage", f"{kpis['discount_usage_rate']:.1f}%")
cols[4].metric("Avg. review rating", f"{kpis['average_review_rating']:.2f} / 5")

row1a, row1b = st.columns(2)
with row1a:
    st.subheader("Purchase amount by gender")
    summary = grouped_purchase_amount(filtered, "gender").sort_values("purchase_amount", ascending=False)
    fig = px.bar(summary, x="gender", y="purchase_amount", color="gender",
                 labels={"gender": "Gender", "purchase_amount": "Total purchase amount (USD)"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with row1b:
    st.subheader("Purchase amount by category")
    summary = category_distribution(filtered)
    fig = px.bar(summary.sort_values("purchase_amount"), x="purchase_amount", y="category",
                 orientation="h", color="category",
                 labels={"purchase_amount": "Total purchase amount (USD)", "category": "Category"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

row2a, row2b = st.columns(2)
with row2a:
    st.subheader("Average purchase by shipping type")
    summary = grouped_purchase_amount(
        filtered, "shipping_type", aggregation="mean", label="average_purchase_amount"
    ).sort_values("average_purchase_amount", ascending=False)
    fig = px.bar(summary, x="shipping_type", y="average_purchase_amount", color="shipping_type",
                 labels={"shipping_type": "Shipping type", "average_purchase_amount": "Average purchase amount (USD)"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with row2b:
    st.subheader("Subscriber comparison")
    summary = subscription_summary(filtered)
    fig = px.bar(summary, x="subscription_status", y="average_purchase_amount",
                 color="subscription_status", hover_data=["customers", "total_purchase_amount"],
                 labels={"subscription_status": "Subscription status",
                         "average_purchase_amount": "Average purchase amount (USD)",
                         "customers": "Unique customers", "total_purchase_amount": "Total purchase amount (USD)"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
row3a, row3b = st.columns(2)
with row3a:
    st.subheader("Discount usage")
    discount = (
        filtered.assign(discount_used=filtered["discount_applied"].eq("Yes"))
        .groupby("category")["discount_used"]
        .mean()
        .mul(100)
        .rename("discount_rate")
        .reset_index()
    )
    fig = px.bar(discount, x="category", y="discount_rate", color="category",
                 labels={"category": "Category", "discount_rate": "Purchases with discount (%)"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with row3b:
    st.subheader("Purchase amount by age group")
    summary = grouped_purchase_amount(filtered, "age_group").sort_values("purchase_amount", ascending=False)
    fig = px.bar(summary, x="age_group", y="purchase_amount", color="age_group",
                 labels={"age_group": "Age group", "purchase_amount": "Total purchase amount (USD)"})
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Product review ratings")
ratings = product_rating_summary(filtered).head(10)
fig = px.bar(ratings.sort_values("average_review_rating"), x="average_review_rating",
             y="item_purchased", orientation="h", color="average_review_rating",
             hover_data=["rating_count"],
             labels={"average_review_rating": "Average review rating", "item_purchased": "Product",
                     "rating_count": "Rating records"})
st.plotly_chart(fig, use_container_width=True)
