from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_FILES = [
    PROJECT_ROOT / "app.py",
    *sorted((PROJECT_ROOT / "pages").glob("*.py")),
]


@pytest.mark.parametrize("app_file", APP_FILES, ids=lambda path: path.name)
def test_streamlit_page_renders_without_exceptions(app_file):
    app = AppTest.from_file(str(app_file), default_timeout=60).run()

    assert not app.exception, [str(error.message) for error in app.exception]


def test_postgres_environment_selection_falls_back_to_csv_without_configuration(monkeypatch):
    for variable in (
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_DB",
    ):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("SALESIQ_DATA_SOURCE", "postgres")

    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=60).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    assert not app.sidebar.radio
    assert not app.sidebar.warning
    assert not any("Using local CSV" in element.value for element in app.get("markdown"))


def test_app_navigation_uses_overview_and_project_name():
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=60).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    assert "Overview" in [element.value for element in app.title]
    styles = "\n".join(element.value for element in app.get("markdown"))
    assert '[data-testid="stSidebarNav"]::before' in styles
    assert 'content: "Sales Dashboard Analysis"' in styles


def test_default_data_source_ui_is_clean(monkeypatch):
    monkeypatch.delenv("SALESIQ_DATA_SOURCE", raising=False)
    app = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=60).run()

    text = "\n".join(element.value for element in app.get("markdown"))
    assert not app.exception, [str(error.message) for error in app.exception]
    assert not app.sidebar.radio
    assert "Data source" not in text
    assert "SalesIQ" not in text
    assert "Customer Shopping Behaviour & Business Intelligence" not in text
    assert "Using local CSV" not in text


def test_power_bi_page_displays_dashboard_screenshot():
    app = AppTest.from_file(
        str(PROJECT_ROOT / "pages" / "5_Power_BI.py"),
        default_timeout=60,
    ).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    assert len(app.get("imgs")) == 1


def test_business_insights_only_uses_suggested_questions():
    app = AppTest.from_file(
        str(PROJECT_ROOT / "pages" / "4_Business_Insights.py"),
        default_timeout=60,
    ).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    assert len(app.text_input) == 0
    assert len(app.selectbox) == 1
    assert len(app.button) == 1


def test_sql_page_only_lists_queries_through_q6():
    app = AppTest.from_file(
        str(PROJECT_ROOT / "pages" / "3_SQL_Analytics.py"),
        default_timeout=60,
    ).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    query_options = app.selectbox[0].options
    assert len(query_options) == 6
    assert all(option.startswith(f"Q{number} ") for number, option in enumerate(query_options, start=1))


def test_segmentation_page_retrains_when_cluster_count_changes():
    app = AppTest.from_file(
        str(PROJECT_ROOT / "pages" / "2_Customer_Segmentation.py"),
        default_timeout=90,
    ).run()
    assert not app.exception, [str(error.message) for error in app.exception]
    assert next(metric.value for metric in app.metric if metric.label == "Clusters") == "2"

    app.selectbox[0].set_value(4).run()

    assert not app.exception, [str(error.message) for error in app.exception]
    assert next(metric.value for metric in app.metric if metric.label == "Clusters") == "4"
