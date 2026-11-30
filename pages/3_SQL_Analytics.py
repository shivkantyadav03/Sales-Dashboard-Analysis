"""Execute predefined PostgreSQL queries or show local CSV equivalents."""

import plotly.express as px
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from src.analytics import csv_query_result
from src.sql_loader import EXECUTABLE_QUERY_IDS, execute_query, load_queries
from src.ui import configure_page, load_page_data, section_heading


configure_page("SQL Business Analytics")
df, engine, _source_name = load_page_data()
section_heading("SQL Business Analytics")

queries = load_queries()
labels = {
    query_id: f"{query_id} — {query.title}"
    for query_id, query in queries.items()
}
query_id = st.selectbox("Choose a business question", options=EXECUTABLE_QUERY_IDS,
                        format_func=lambda value: labels[value])

if engine is not None:
    try:
        result = execute_query(engine, query_id)
        st.success("Executed the predefined query against PostgreSQL.")
    except (ValueError, RuntimeError):
        st.error("The PostgreSQL table/schema is incompatible or the selected query is not executable. Review the notebook-prepared customer schema.")
        st.stop()
    except SQLAlchemyError as exc:
        # Do not display exception text: a database driver may include connection details.
        st.error(f"PostgreSQL query failed ({type(exc).__name__}). Check database availability and permissions.")
        st.stop()
else:
    result = csv_query_result(df, query_id)

st.dataframe(result, use_container_width=True, hide_index=True)
if not result.empty:
    numeric = [column for column in result.select_dtypes(include="number").columns]
    dimensions = [column for column in result.columns if column not in numeric]
    if numeric and dimensions:
        chart_dimension = dimensions[-1]
        chart_measure = numeric[-1]
        fig = px.bar(
            result.head(20),
            x=chart_dimension,
            y=chart_measure,
            labels={chart_dimension: chart_dimension.replace("_", " ").title(),
                    chart_measure: chart_measure.replace("_", " ").title()},
        )
        st.plotly_chart(fig, use_container_width=True)
with st.expander("View original SQL source"):
    st.code(queries[query_id].sql, language="sql")
