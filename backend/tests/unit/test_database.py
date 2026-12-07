from unittest.mock import MagicMock

from app.core.config import Settings
from app.core.database import create_database_engine, transaction


def test_engine_creation_does_not_open_database_connection():
    config = Settings(database_url="postgresql+psycopg://user:pass@127.0.0.1:5432/isolated_test")
    engine = create_database_engine(config)
    try:
        assert engine.url.database == "isolated_test"
        assert engine.pool.checkedout() == 0
    finally:
        engine.dispose()


def test_transaction_uses_session_transaction_context():
    session = MagicMock()
    context = MagicMock()
    session.begin.return_value = context
    with transaction(session) as actual:
        assert actual is session
    context.__enter__.assert_called_once()
    context.__exit__.assert_called_once_with(None, None, None)
