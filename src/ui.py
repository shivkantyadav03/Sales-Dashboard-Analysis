"""Shared Streamlit setup, data loading and presentation helpers."""

import os
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from .config import create_postgres_engine
from .data import PROJECT_ROOT, load_customer_data


PAGE_CSS = """
<style>
    .block-container {padding-top: 1.6rem; padding-bottom: 2rem; max-width: 1440px;}
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(33, 99, 150, .09), rgba(56, 161, 133, .08));
        border: 1px solid rgba(100, 116, 139, .18);
        border-radius: 12px;
        padding: 14px 16px;
    }
    [data-testid="stSidebar"] {border-right: 1px solid rgba(100, 116, 139, .18);}

</style>
"""

@st.cache_data(show_spinner=False)
def _load_csv_cached(path: str) -> pd.DataFrame:
    return load_customer_data(source="csv", csv_path=path)


def configure_page(title: str) -> None:
    st.set_page_config(
        page_title=f"{title} | Sales Dashboard Analysis",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def load_page_data() -> tuple[pd.DataFrame, Any | None, str]:
    """Load the configured source silently, with a CSV fallback."""
    selection = os.getenv("SALESIQ_DATA_SOURCE", "csv").strip().casefold()
    if selection == "csv":
        df = _load_csv_cached(str((PROJECT_ROOT / "customer_shopping_behavior.csv").resolve()))
        return df, None, "CSV"
    if selection != "postgres":
        raise ValueError("SALESIQ_DATA_SOURCE must be either 'csv' or 'postgres'.")

    try:
        engine = st.session_state.get("salesiq_postgres_engine")
        if engine is None:
            engine = create_postgres_engine()
            st.session_state["salesiq_postgres_engine"] = engine
        df = load_customer_data(source="postgres", engine=engine)
        return df, engine, "PostgreSQL"
    except (ValueError, SQLAlchemyError, RuntimeError, ImportError, OSError):
        df = _load_csv_cached(str((PROJECT_ROOT / "customer_shopping_behavior.csv").resolve()))
        return df, None, "CSV fallback"


def section_heading(title: str, subtitle: str | None = None) -> None:
    st.title(title)
    if subtitle:
        st.caption(subtitle)


def dataframe_download(df: pd.DataFrame, filename: str, label: str = "Download CSV") -> None:
    st.download_button(
        label=label,
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
    )


def existing_asset(name: str) -> Path:
    """Resolve a known project asset without accepting a user-supplied path."""
    return PROJECT_ROOT / name
