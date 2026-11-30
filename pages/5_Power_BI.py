"""Access the preserved original Power BI dashboard."""

import streamlit as st

from src.ui import configure_page, existing_asset, section_heading


configure_page("Power BI Dashboard")
section_heading("Customer Behavior Dashboard")

pbix_path = existing_asset("Sales Dashboard Analysis.pbix")
if not pbix_path.is_file():
    st.error("The original Power BI file was not found in the project folder.")
    st.stop()

preview_path = existing_asset("assets/customer_behavior_dashboard.png")
if preview_path.is_file():
    st.image(
        preview_path,
        caption="Preview of the existing Power BI customer behavior dashboard",
        use_container_width=True,
    )

st.download_button(
    "Download Power BI dashboard",
    data=pbix_path.read_bytes(),
    file_name=pbix_path.name,
    mime="application/octet-stream",
)
st.caption("Download the PBIX and open it in Power BI Desktop.")
