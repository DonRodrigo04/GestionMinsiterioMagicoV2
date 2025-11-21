# services/db.py

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Generator, Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker, declarative_base

# URL de la base de datos: se puede sobreescribir con la variable de entorno DATABASE_URL
SQLALCHEMY_DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "sqlite:///./ministerio_magia.db",
)

# Parámetros especiales para SQLite 
connect_args = {}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Engine principal de SQLAlchemy
engine: Engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args,
    future=True,
    echo=os.getenv("SQLALCHEMY_ECHO", "0") == "1",
)

# Factoría de sesiones ligadas al engine
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    bind=engine,
    class_=Session,
)

# Base para todos los modelos ORM
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Dependencia para FastAPI que proporciona una sesión de base de datos
    y se asegura de cerrarla al finalizar la petición.
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """
    Context manager para trabajar con una sesión de base de datos
    que hace commit si todo va bien y rollback si ocurre una excepción.
    """
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """
    Inicializa la base de datos creando todas las tablas definidas
    en los modelos que heredan de Base.
    """
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
