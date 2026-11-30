"""Sales Dashboard Analysis overview Streamlit page."""

import plotly.express as px
import streamlit as st

from src.analytics import calculate_kpis, category_distribution, grouped_purchase_amount
from src.ui import configure_page, load_page_data, section_heading


configure_page("Overview")
df, _engine, _source_name = load_page_data()

section_heading("Overview")

kpis = calculate_kpis(df)
cols = st.columns(5)
cols[0].metric("Customer records", f"{kpis['total_records']:,}")
cols[1].metric("Unique customers", f"{kpis['unique_customers']:,}")
cols[2].metric("Total purchase amount", f"${kpis['total_purchase_amount']:,.0f}")
cols[3].metric("Average purchase amount", f"${kpis['average_purchase_amount']:.2f}")
cols[4].metric("Average review rating", f"{kpis['average_review_rating']:.2f} / 5")

left, right = st.columns(2)
with left:
    st.subheader("Purchase amount by gender")
    gender = grouped_purchase_amount(df, "gender").sort_values("purchase_amount", ascending=False)
    fig = px.bar(
        gender,
        x="gender",
        y="purchase_amount",
        color="gender",
        labels={"gender": "Gender", "purchase_amount": "Total purchase amount (USD)"},
        text_auto=",.0f",
    )
    fig.update_layout(showlegend=False, yaxis_title="Purchase amount (USD)")
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Category contribution")
    categories = category_distribution(df)
    fig = px.pie(
        categories,
        names="category",
        values="purchase_amount",
        hole=0.55,
        labels={"category": "Category", "purchase_amount": "Purchase amount (USD)"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Key verified observations")
summary = category_distribution(df).iloc[0]
gender_top = grouped_purchase_amount(df, "gender").sort_values("purchase_amount", ascending=False).iloc[0]
subs = df.groupby("subscription_status")["purchase_amount"].mean()
st.markdown(
    f"- **{summary['category']}** is the largest category by total purchase amount "
    f"(${summary['purchase_amount']:,.0f}).\n"
    f"- **{gender_top['gender']}** contributes the larger gender total "
    f"(${gender_top['purchase_amount']:,.0f}).\n"
    f"- Average purchase amount: **${subs['Yes']:.2f}** for subscribers and "
    f"**${subs['No']:.2f}** for non-subscribers."
)
