import pytest


@pytest.fixture(scope="session")
def postgres_test_url():
    """Integration tests are opt-in and require a separately provisioned test DB."""
    from app.core.config import settings

    url = settings.test_database_url
    if not url:
        pytest.skip("TEST_DATABASE_URL absent: aucun accès à la base applicative.")
    from sqlalchemy.engine import make_url

    app_url = make_url(settings.database_url)
    candidate = make_url(url)
    if (candidate.host, candidate.port or 5432, candidate.database) == (
        app_url.host, app_url.port or 5432, app_url.database
    ):
        pytest.fail("TEST_DATABASE_URL doit désigner une base séparée.")
    return url
