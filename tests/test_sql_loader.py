from pathlib import Path
from types import SimpleNamespace

import pytest

from src.sql_loader import (
    DEFAULT_SQL_PATH,
    EXECUTABLE_QUERY_IDS,
    execute_query,
    load_queries,
)


def test_queries_are_loaded_from_existing_file_without_q7():
    original = DEFAULT_SQL_PATH.read_bytes()
    queries = load_queries()

    assert tuple(queries) == EXECUTABLE_QUERY_IDS
    assert "Q7" not in queries
    assert len(queries) == 6
    assert all(query.sql for query in queries.values())
    assert tuple(queries) == ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6")
    assert DEFAULT_SQL_PATH.read_bytes() == original


def test_q7_is_not_executable_and_does_not_open_a_connection():
    class UnexpectedConnection:
        def __enter__(self):
            raise AssertionError("Q7 must be rejected before connecting.")

        def __exit__(self, *_args):
            return False

    engine = SimpleNamespace(
        dialect=SimpleNamespace(name="postgresql"),
        connect=lambda: UnexpectedConnection(),
    )
    with pytest.raises(ValueError, match="not an executable query"):
        execute_query(engine, "Q7")


def test_loader_rejects_missing_required_query_section(tmp_path: Path):
    sql_path = tmp_path / "queries.sql"
    sql_path.write_text("-- Q1. first\nSELECT 1;\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing required query section"):
        load_queries(sql_path)


def test_loader_rejects_non_select_sql(tmp_path: Path):
    query_ids = [1, 2, 3, 4, 5, 6]
    sql_path = tmp_path / "queries.sql"
    sql_path.write_text(
        "".join(f"-- Q{query_id}. query {query_id}\nSELECT {query_id};\n" for query_id in query_ids)
        .replace("SELECT 1;", "DELETE FROM customer;"),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="not a read-only SELECT"):
        load_queries(sql_path)


def test_loader_rejects_data_modifying_cte(tmp_path: Path):
    query_ids = [1, 2, 3, 4, 5, 6]
    sql_path = tmp_path / "queries.sql"
    sections = []
    for query_id in query_ids:
        statement = "WITH changed AS (DELETE FROM customer RETURNING *) SELECT * FROM changed;" if query_id == 1 else f"SELECT {query_id};"
        sections.append(f"-- Q{query_id}. query {query_id}\n{statement}\n")
    sql_path.write_text("".join(sections), encoding="utf-8")

    with pytest.raises(ValueError, match="contains a write operation"):
        load_queries(sql_path)
