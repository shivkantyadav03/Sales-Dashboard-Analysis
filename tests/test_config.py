import pytest

from src.config import get_postgres_url


def test_postgres_url_uses_environment_values_and_escapes_special_password():
    url = get_postgres_url(
        {
            "POSTGRES_USER": "analyst",
            "POSTGRES_PASSWORD": "dummy:p@ss/word",
            "POSTGRES_HOST": "db.example",
            "POSTGRES_PORT": "5544",
            "POSTGRES_DB": "customer_behavior",
        }
    )

    assert url.drivername == "postgresql+psycopg2"
    assert url.username == "analyst"
    assert url.password == "dummy:p@ss/word"
    assert url.host == "db.example"
    assert url.port == 5544
    assert url.database == "customer_behavior"


def test_postgres_url_reports_missing_credentials():
    with pytest.raises(ValueError, match="POSTGRES_USER, POSTGRES_PASSWORD"):
        get_postgres_url({})


@pytest.mark.parametrize("port", ["invalid", "0", "65536"])
def test_postgres_url_rejects_invalid_port(port):
    with pytest.raises(ValueError, match="POSTGRES_PORT"):
        get_postgres_url(
            {"POSTGRES_USER": "analyst", "POSTGRES_PASSWORD": "dummy", "POSTGRES_PORT": port}
        )
