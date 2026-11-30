"""Local, rule-based question answering grounded in dataset calculations."""

import streamlit as st

from src.business_insights import SUGGESTED_QUESTIONS, answer_business_question
from src.segmentation import enrich_cluster_profiles, fit_customer_segments
from src.ui import configure_page, load_page_data, section_heading


configure_page("AI Business Insights")
df, _engine, _source_name = load_page_data()
section_heading("Business Insights")

suggested = st.selectbox("Suggested question", options=SUGGESTED_QUESTIONS)

cluster_profiles = None
if "cluster" in suggested.casefold():
    with st.spinner("Calculating reproducible customer segments..."):
        segmentation = fit_customer_segments(df)
        cluster_profiles = enrich_cluster_profiles(
            segmentation.profiles, segmentation.assignments
        )

if st.button("Generate insight", type="primary"):
    insight = answer_business_question(
        df, suggested, cluster_profiles=cluster_profiles
    )
    st.subheader(insight.kind)
    st.write(insight.answer)
    if insight.evidence:
        st.markdown("**Evidence**")
        st.write(insight.evidence)
