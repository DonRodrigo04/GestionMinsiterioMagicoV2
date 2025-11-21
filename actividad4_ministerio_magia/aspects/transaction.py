from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, Optional

from sqlalchemy.orm import Session

from services.db import SessionLocal


def transactional() -> Callable:
    """
    Decorador AOP que gestiona una transacción de base de datos
    alrededor de la ejecución de la función, reutilizando una sesión
    existente si se pasa como parámetro o creando una nueva en caso contrario.
    """
    def decorator(func: Callable) -> Callable:
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                db: Optional[Session] = kwargs.get("db")
                propia = False
                if db is None:
                    db = SessionLocal()
                    kwargs["db"] = db
                    propia = True

                try:
                    resultado = await func(*args, **kwargs)
                    db.commit()
                    return resultado
                except Exception:
                    db.rollback()
                    raise
                finally:
                    if propia:
                        db.close()

            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            db: Optional[Session] = kwargs.get("db")
            propia = False
            if db is None:
                db = SessionLocal()
                kwargs["db"] = db
                propia = True

            try:
                resultado = func(*args, **kwargs)
                db.commit()
                return resultado
            except Exception:
                db.rollback()
                raise
            finally:
                if propia:
                    db.close()

        return sync_wrapper

    return decorator