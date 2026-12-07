from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


def test_isolated_postgres_database_is_reachable(postgres_test_url):
    engine = create_engine(postgres_test_url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("select current_database()"))
            assert connection.dialect.name == "postgresql"
            assert connection.scalar(text("select version_num from alembic_version")) == "0001_identity"
    finally:
        engine.dispose()
