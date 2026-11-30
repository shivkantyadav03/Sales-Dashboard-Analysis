import pandas as pd
import pytest
from sqlalchemy import Float, Integer, String

import src.data as data_module
from src.data import (
    AGE_GROUP_LABELS,
    DEFAULT_CSV_PATH,
    FREQUENCY_DAYS,
    PREPARED_COLUMNS,
    load_customer_data,
    prepare_customer_data,
)


def test_project_csv_matches_notebook_prepared_schema_and_transforms():
    prepared = load_customer_data()
    original = pd.read_csv(DEFAULT_CSV_PATH)

    assert len(original) == 3900
    assert original["Customer ID"].nunique() == 3900
    assert original["Review Rating"].isna().sum() == 37
    assert len(prepared) == 3900
    assert tuple(prepared.columns) == PREPARED_COLUMNS
    assert prepared["customer_id"].nunique() == len(prepared)
    assert prepared["review_rating"].notna().all()
    assert set(prepared["age_group"].astype(str)) == set(AGE_GROUP_LABELS)
    assert prepared["purchase_frequency_days"].notna().all()
    assert set(prepared["purchase_frequency_days"]) == set(FREQUENCY_DAYS.values())
    assert "promo_code_used" not in prepared.columns
    assert "age_group" in prepared.columns


def test_rating_imputation_uses_category_median_and_frequency_mapping():
    raw = pd.read_csv(DEFAULT_CSV_PATH)
    expected_medians = raw.groupby("Category")["Review Rating"].median()

    prepared = prepare_customer_data(raw)
    missing_rating_rows = raw["Review Rating"].isna()

    assert prepared.loc[missing_rating_rows, "review_rating"].notna().all()
    for index in raw.index[missing_rating_rows]:
        category = raw.loc[index, "Category"]
        assert prepared.loc[index, "review_rating"] == expected_medians[category]
    assert prepared.loc[raw["Frequency of Purchases"] == "Weekly", "purchase_frequency_days"].eq(7).all()


def test_preparation_rejects_mismatched_discount_and_promo_columns():
    raw = pd.read_csv(DEFAULT_CSV_PATH).head(3)
    raw.loc[0, "Promo Code Used"] = "changed"

    with pytest.raises(ValueError, match="refusing to discard"):
        prepare_customer_data(raw)


def test_preparation_rejects_duplicate_customer_ids():
    raw = pd.read_csv(DEFAULT_CSV_PATH).head(3)
    raw.loc[1, "Customer ID"] = raw.loc[0, "Customer ID"]

    with pytest.raises(ValueError, match="Customer ID must be present and unique"):
        prepare_customer_data(raw)


def test_preparation_rejects_invalid_numeric_values():
    raw = pd.read_csv(DEFAULT_CSV_PATH).head(3)
    raw["Purchase Amount (USD)"] = raw["Purchase Amount (USD)"].astype(object)
    raw.loc[0, "Purchase Amount (USD)"] = "not-a-number"

    with pytest.raises(ValueError):
        prepare_customer_data(raw)


def test_postgres_source_requires_engine():
    with pytest.raises(ValueError, match="SQLAlchemy engine is required"):
        load_customer_data(source="postgres")


def test_postgres_schema_validation_requires_exact_prepared_columns(monkeypatch):
    class FakeInspector:
        def __init__(self, columns):
            self.columns = columns

        def has_table(self, table_name):
            assert table_name == "customer"
            return True

        def get_columns(self, table_name):
            assert table_name == "customer"
            return self.columns

    valid_columns = [
        {
            "name": column,
            "type": (
                Float()
                if column == "review_rating"
                else Integer()
                if column in {"customer_id", "age", "purchase_amount", "previous_purchases", "purchase_frequency_days"}
                else String()
            ),
        }
        for column in PREPARED_COLUMNS
    ]
    monkeypatch.setattr(
        data_module,
        "inspect",
        lambda connection: FakeInspector(valid_columns),
    )
    assert data_module.validate_customer_table_schema(object()) == list(PREPARED_COLUMNS)

    monkeypatch.setattr(
        data_module,
        "inspect",
        lambda connection: FakeInspector(
            [column for column in valid_columns if column["name"] != "age_group"]
        ),
    )
    with pytest.raises(RuntimeError, match="missing: age_group"):
        data_module.validate_customer_table_schema(object())

    invalid_types = [
        {"name": column["name"], "type": String() if column["name"] == "age" else column["type"]}
        for column in valid_columns
    ]
    monkeypatch.setattr(
        data_module,
        "inspect",
        lambda connection: FakeInspector(invalid_types),
    )
    with pytest.raises(RuntimeError, match="age \\(expected numeric\\)"):
        data_module.validate_customer_table_schema(object())
