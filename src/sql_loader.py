"""Read-only execution of named queries from the existing PostgreSQL SQL file."""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine

from .data import PROJECT_ROOT, validate_customer_table_schema


DEFAULT_SQL_PATH = PROJECT_ROOT / "customer_behavior_sql_queries.sql"
EXECUTABLE_QUERY_IDS = ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6")
_QUERY_HEADER = re.compile(r"(?m)^--\s*Q(\d+)\.\s*(.*?)\s*$")
_LINE_COMMENT = re.compile(r"--[^\r\n]*")
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_STRING_LITERAL = re.compile(r"'(?:''|[^'])*'")
_WRITE_KEYWORD = re.compile(r"\b(INSERT|UPDATE|DELETE|MERGE|TRUNCATE|DROP|ALTER|CREATE|GRANT|REVOKE)\b", re.IGNORECASE)


@dataclass(frozen=True)
class SQLQuery:
    query_id: str
    title: str
    sql: str


def _validate_read_only_query(query_id: str, sql: str) -> None:
    statement = _BLOCK_COMMENT.sub("", _LINE_COMMENT.sub("", sql)).strip()
    if not re.match(r"^(SELECT|WITH)\b", statement, re.IGNORECASE):
        raise ValueError(f"{query_id} is not a read-only SELECT query.")
    without_strings = _STRING_LITERAL.sub("''", statement)
    if _WRITE_KEYWORD.search(without_strings):
        raise ValueError(f"{query_id} contains a write operation.")
    if statement.endswith(";"):
        statement = statement[:-1].rstrip()
    if ";" in statement:
        raise ValueError(f"{query_id} contains multiple SQL statements.")


def load_queries(sql_path: str | Path | None = None) -> dict[str, SQLQuery]:
    """Load executable query text directly from the existing SQL source file."""
    path = Path(sql_path) if sql_path is not None else DEFAULT_SQL_PATH
    if not path.is_file():
        raise FileNotFoundError(f"SQL query file not found: {path}")

    source = path.read_text(encoding="utf-8")
    headers = list(_QUERY_HEADER.finditer(source))
    all_ids = [f"Q{match.group(1)}" for match in headers]
    duplicates = sorted({query_id for query_id in all_ids if all_ids.count(query_id) > 1})
    if duplicates:
        raise ValueError("Duplicate query heading(s): " + ", ".join(duplicates))
    by_id = {f"Q{match.group(1)}": (index, match) for index, match in enumerate(headers)}

    missing = [query_id for query_id in EXECUTABLE_QUERY_IDS if query_id not in by_id]
    if missing:
        raise ValueError("SQL source is missing required query section(s): " + ", ".join(missing))

    queries: dict[str, SQLQuery] = {}
    for query_id in EXECUTABLE_QUERY_IDS:
        index, match = by_id[query_id]
        end = headers[index + 1].start() if index + 1 < len(headers) else len(source)
        sql = source[match.end() : end].strip()
        if not sql:
            raise ValueError(f"{query_id} has no SQL statement.")
        _validate_read_only_query(query_id, sql)
        queries[query_id] = SQLQuery(
            query_id=query_id,
            title=match.group(2).strip(),
            sql=sql,
        )
    return queries


def execute_query(
    engine: Engine,
    query_id: str,
    sql_path: str | Path | None = None,
) -> pd.DataFrame:
    """Execute one approved query in a read-only PostgreSQL transaction."""
    if engine.dialect.name != "postgresql":
        raise ValueError("The existing SQL query file uses PostgreSQL syntax.")

    queries = load_queries(sql_path)
    try:
        query = queries[query_id]
    except KeyError as exc:
        raise ValueError(
            f"{query_id!r} is not an executable query. Available queries: "
            + ", ".join(queries)
        ) from exc

    with engine.connect() as connection:
        connection.exec_driver_sql("SET TRANSACTION READ ONLY")
        validate_customer_table_schema(connection)
        result = connection.exec_driver_sql(query.sql)
        return pd.DataFrame.from_records(result.fetchall(), columns=result.keys())
