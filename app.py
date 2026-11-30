"""Streamlit entry point with explicit navigation labels."""

import streamlit as st


pages = [
    st.Page("pages/0_Overview.py", title="Overview", default=True),
    st.Page("pages/1_Sales_Analytics.py", title="Sales Analytics"),
    st.Page("pages/2_Customer_Segmentation.py", title="Customer Segmentation"),
    st.Page("pages/3_SQL_Analytics.py", title="SQL Business Analytics"),
    st.Page("pages/4_Business_Insights.py", title="Business Insights"),
    st.Page("pages/5_Power_BI.py", title="Power BI Dashboard"),
]

st.markdown(
    """
    <style>
    [data-testid="stSidebarNav"]::before {
        content: "Sales Dashboard Analysis";
        display: block;
        padding: 1rem 1rem 1.25rem;
        color: var(--text-color);
        font-size: 1.25rem;
        font-weight: 600;
        line-height: 1.35;
        white-space: normal;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.navigation(pages).run()
