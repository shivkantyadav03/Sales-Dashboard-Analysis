"""CSV preparation and read-only access to the prepared PostgreSQL table."""

from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
from sqlalchemy import Engine, Float, Integer, Numeric, String, inspect


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV_PATH = PROJECT_ROOT / "customer_shopping_behavior.csv"
CUSTOMER_TABLE = "customer"

RAW_COLUMNS = (
    "Customer ID",
    "Age",
    "Gender",
    "Item Purchased",
    "Category",
    "Purchase Amount (USD)",
    "Location",
    "Size",
    "Color",
    "Season",
    "Review Rating",
    "Subscription Status",
    "Shipping Type",
    "Discount Applied",
    "Promo Code Used",
    "Previous Purchases",
    "Payment Method",
    "Frequency of Purchases",
)
TEXT_COLUMNS = (
    "Gender",
    "Item Purchased",
    "Category",
    "Location",
    "Size",
    "Color",
    "Season",
    "Subscription Status",
    "Shipping Type",
    "Discount Applied",
    "Promo Code Used",
    "Payment Method",
    "Frequency of Purchases",
)

# This is the exact column set written by notebook cell 19 after its cleaning
# and feature-engineering cells, including the field consumed by SQL Q10.
PREPARED_COLUMNS = (
    "customer_id",
    "age",
    "gender",
    "item_purchased",
    "category",
    "purchase_amount",
    "location",
    "size",
    "color",
    "season",
    "review_rating",
    "subscription_status",
    "shipping_type",
    "discount_applied",
    "previous_purchases",
    "payment_method",
    "frequency_of_purchases",
    "age_group",
    "purchase_frequency_days",
)
NUMERIC_COLUMN_TYPES = {
    "customer_id": (Integer,),
    "age": (Integer,),
    "purchase_amount": (Integer, Numeric),
    "review_rating": (Float, Numeric),
    "previous_purchases": (Integer,),
    "purchase_frequency_days": (Integer,),
}

AGE_GROUP_LABELS = ("Young Adult", "Adult", "Middle-aged", "Senior")
FREQUENCY_DAYS = {
    "Fortnightly": 14,
    "Weekly": 7,
    "Monthly": 30,
    "Quarterly": 90,
    "Bi-Weekly": 14,
    "Annually": 365,
    "Every 3 Months": 90,
}


def prepare_customer_data(raw: pd.DataFrame) -> pd.DataFrame:
    """Apply the notebook's established cleaning and feature engineering."""
    missing = [column for column in RAW_COLUMNS if column not in raw.columns]
    extra = [column for column in raw.columns if column not in RAW_COLUMNS]
    if missing or extra:
        details = []
        if missing:
            details.append("missing columns: " + ", ".join(missing))
        if extra:
            details.append("unexpected columns: " + ", ".join(map(str, extra)))
        raise ValueError("CSV schema does not match the project dataset (" + "; ".join(details) + ").")

    df = raw.loc[:, RAW_COLUMNS].copy()
    numeric_columns = ("Age", "Purchase Amount (USD)", "Previous Purchases", "Review Rating")
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="raise")
    required_values = [
        column
        for column in RAW_COLUMNS
        if column not in {"Review Rating"}
    ]
    missing_values = [
        column for column in required_values if df[column].isna().any()
    ]
    if missing_values:
        raise ValueError(
            "Required dataset fields contain missing values: "
            + ", ".join(missing_values)
        )
    invalid_text = [
        column
        for column in TEXT_COLUMNS
        if not df[column].map(lambda value: isinstance(value, str) and bool(value.strip())).all()
    ]
    if invalid_text:
        raise ValueError(
            "Categorical fields must contain non-empty text values: "
            + ", ".join(invalid_text)
        )
    non_finite = [
        column
        for column in ("Age", "Purchase Amount (USD)", "Previous Purchases")
        if not np.isfinite(df[column].to_numpy(dtype=float)).all()
    ]
    if non_finite:
        raise ValueError(
            "Numeric fields contain non-finite values: " + ", ".join(non_finite)
        )
    if not df["Review Rating"].dropna().between(1, 5).all():
        raise ValueError("Review Rating must be between 1 and 5 when present.")
    if not (df["Previous Purchases"] >= 0).all():
        raise ValueError("Previous Purchases must be zero or greater.")
    if not np.equal(df["Previous Purchases"] % 1, 0).all():
        raise ValueError("Previous Purchases must contain whole numbers.")

    promo_matches_discount = df["Discount Applied"].eq(df["Promo Code Used"])
    both_missing = df["Discount Applied"].isna() & df["Promo Code Used"].isna()
    if not (promo_matches_discount | both_missing).all():
        raise ValueError(
            "'Discount Applied' and 'Promo Code Used' differ; refusing to discard "
            "the promo-code field."
        )

    if df["Customer ID"].isna().any() or df["Customer ID"].duplicated().any():
        raise ValueError("Customer ID must be present and unique for this customer-level dataset.")

    df["Review Rating"] = df.groupby("Category")["Review Rating"].transform(
        lambda ratings: ratings.fillna(ratings.median())
    )
    if df["Review Rating"].isna().any():
        raise ValueError("Review Rating could not be imputed for every category.")

    df.columns = df.columns.str.lower().str.replace(" ", "_", regex=False)
    df = df.rename(columns={"purchase_amount_(usd)": "purchase_amount"})
    df["age_group"] = pd.qcut(df["age"], q=4, labels=AGE_GROUP_LABELS)

    df["purchase_frequency_days"] = df["frequency_of_purchases"].map(FREQUENCY_DAYS)
    if df["purchase_frequency_days"].isna().any():
        unknown = sorted(
            df.loc[df["purchase_frequency_days"].isna(), "frequency_of_purchases"]
            .dropna()
            .unique()
        )
        if unknown:
            raise ValueError("Unmapped purchase frequency value(s): " + ", ".join(unknown))
        raise ValueError("Frequency of Purchases cannot be missing.")

    df = df.drop(columns=["promo_code_used"])
    if tuple(df.columns) != PREPARED_COLUMNS:
        raise RuntimeError("Prepared dataset columns do not match the notebook output schema.")
    return df


def validate_customer_table_schema(connection: object) -> list[str]:
    """Require the table produced by the notebook's PostgreSQL load cell."""
    inspector = inspect(connection)
    if not inspector.has_table(CUSTOMER_TABLE):
        raise RuntimeError(
            "PostgreSQL table 'customer' was not found in the active schema. "
            "Run the notebook's PostgreSQL preparation/load cells first."
        )

    columns = inspector.get_columns(CUSTOMER_TABLE)
    actual = [column["name"] for column in columns]
    missing = [column for column in PREPARED_COLUMNS if column not in actual]
    extra = [column for column in actual if column not in PREPARED_COLUMNS]
    if missing or extra:
        details = []
        if missing:
            details.append("missing: " + ", ".join(missing))
        if extra:
            details.append("unexpected: " + ", ".join(extra))
        raise RuntimeError(
            "PostgreSQL table 'customer' does not match the prepared notebook schema ("
            + "; ".join(details)
            + "). Recreate or migrate the table deliberately before using SQL analysis."
        )
    wrong_types = []
    for column in columns:
        name = column["name"]
        expected = NUMERIC_COLUMN_TYPES.get(name, (String,))
        if not isinstance(column["type"], expected):
            expected_label = "numeric" if name in NUMERIC_COLUMN_TYPES else "text"
            wrong_types.append(f"{name} (expected {expected_label})")
    if wrong_types:
        raise RuntimeError(
            "PostgreSQL table 'customer' has incompatible column type(s): "
            + ", ".join(wrong_types)
            + ". Recreate or migrate the table deliberately before using SQL analysis."
        )
    return actual


def load_postgres_customer_data(engine: Engine) -> pd.DataFrame:
    """Read the notebook-prepared customer table in a read-only transaction."""
    if engine.dialect.name != "postgresql":
        raise ValueError("The SQL analysis data source requires PostgreSQL.")

    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        validate_customer_table_schema(connection)
        result = connection.exec_driver_sql("SELECT * FROM customer")
        return pd.DataFrame.from_records(result.fetchall(), columns=result.keys())


def load_customer_data(
    source: Literal["csv", "postgres"] = "csv",
    *,
    csv_path: str | Path | None = None,
    engine: Engine | None = None,
) -> pd.DataFrame:
    """Load prepared data from the project CSV or prepared PostgreSQL table."""
    if source == "csv":
        if engine is not None:
            raise ValueError("Do not provide a database engine when source='csv'.")
        path = Path(csv_path) if csv_path is not None else DEFAULT_CSV_PATH
        if not path.is_file():
            raise FileNotFoundError(f"Customer dataset not found: {path}")
        return prepare_customer_data(pd.read_csv(path))
    if source == "postgres":
        if csv_path is not None:
            raise ValueError("Do not provide csv_path when source='postgres'.")
        if engine is None:
            raise ValueError("An active PostgreSQL SQLAlchemy engine is required.")
        return load_postgres_customer_data(engine)
    raise ValueError("source must be either 'csv' or 'postgres'.")
