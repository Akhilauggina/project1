
import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


_engine = None
_Session = None
_engine_url = None



def database_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite:///./accessflow.db")

    if url.startswith("postgres://"):
        url = url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )
    elif url.startswith("postgresql://"):
        url = url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    return url


def get_engine():
    global _engine, _Session, _engine_url

    url = database_url()

    if _engine is not None and _engine_url != url:
        _engine.dispose()
        _engine = None
        _Session = None

    if _engine is None:
        connect_args = (
            {"check_same_thread": False}
            if url.startswith("sqlite")
            else {}
        )

        _engine = create_engine(
            url,
            connect_args=connect_args,
            pool_pre_ping=True
        )

        _engine_url = url

        if url.startswith("sqlite"):

            @event.listens_for(_engine, "connect")
            def _enable_fk(dbapi_conn, _record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        _Session = sessionmaker(
            bind=_engine,
            autoflush=False,
            autocommit=False
        )

    return _engine


def open_session():
    get_engine()
    return _Session()


def reset_engine():
    global _engine, _Session, _engine_url

    if _engine is not None:
        _engine.dispose()

    _engine = None
    _Session = None
    _engine_url = None


def init_db():
    from app import models

    Base.metadata.create_all(bind=get_engine())


def drop_db():
    from app import models

    Base.metadata.drop_all(bind=get_engine())
