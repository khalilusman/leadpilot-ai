"""Database connection setup: the engine, the session factory and get_session()."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: opens one session per request and always closes it.

    It does not start a transaction. The service decides where the transaction begins and ends.
    """
    with SessionLocal() as session:
        yield session
