from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import Engine, create_engine as sqlalchemy_create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, settings


def create_database_engine(config: Settings = settings) -> Engine:
    """Construit un engine sans ouvrir de connexion réseau."""
    return sqlalchemy_create_engine(
        config.database_url,
        pool_pre_ping=True,
        pool_size=config.db_pool_size,
        max_overflow=config.db_max_overflow,
        pool_timeout=config.db_pool_timeout,
        pool_recycle=config.db_pool_recycle,
        connect_args={"connect_timeout": config.db_connect_timeout},
    )


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, class_=Session, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Dépendance FastAPI. Le propriétaire de la transaction est le service appelant."""
    session = SessionLocal()
    try:
        yield session
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def transaction(session: Session) -> Iterator[Session]:
    """Valide la transaction au succès et l'annule si le bloc échoue."""
    with session.begin():
        yield session


def dispose_database_engine() -> None:
    engine.dispose()
