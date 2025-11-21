# aspects/audit.py

from __future__ import annotations

import asyncio
import functools
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger("ministerio_magia.audit.aspect")


def audit_log(accion: Optional[str] = None, entidad: Optional[str] = None) -> Callable:
    """
    Decorador que registra en logs la ejecución de una función,
    incluyendo el usuario si está disponible como current_user o user.
    Soporta funciones síncronas y asíncronas.
    """
    def decorator(func: Callable) -> Callable:
        nombre_accion = accion or func.__name__

        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                usuario = kwargs.get("current_user") or kwargs.get("user")
                actor_id = getattr(usuario, "id", None)
                actor_name = getattr(usuario, "username", None)

                logger.info(
                    "AUDIT start",
                    extra={
                        "accion": nombre_accion,
                        "entidad": entidad,
                        "actor_id": actor_id,
                        "actor_name": actor_name,
                        "hechizo_id": None,
                        "usuario_id": actor_id,
                        "resultado": None,
                        "detalle": None,
                    },
                )

                try:
                    resultado = await func(*args, **kwargs)
                    logger.info(
                        "AUDIT success",
                        extra={
                            "accion": nombre_accion,
                            "entidad": entidad,
                            "actor_id": actor_id,
                            "actor_name": actor_name,
                            "hechizo_id": None,
                            "usuario_id": actor_id,
                            "resultado": None,
                            "detalle": None,
                        },
                    )
                    return resultado
                except Exception as exc:
                    logger.exception(
                        "AUDIT error",
                        extra={
                            "accion": nombre_accion,
                            "entidad": entidad,
                            "actor_id": actor_id,
                            "actor_name": actor_name,
                            "hechizo_id": None,
                            "usuario_id": actor_id,
                            "resultado": None,
                            "detalle": repr(exc),
                        },
                    )
                    raise

            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            usuario = kwargs.get("current_user") or kwargs.get("user")
            actor_id = getattr(usuario, "id", None)
            actor_name = getattr(usuario, "username", None)

            logger.info(
                "AUDIT start",
                extra={
                    "accion": nombre_accion,
                    "entidad": entidad,
                    "actor_id": actor_id,
                    "actor_name": actor_name,
                    "hechizo_id": None,
                    "usuario_id": actor_id,
                    "resultado": None,
                    "detalle": None,
                },
            )

            try:
                resultado = func(*args, **kwargs)
                logger.info(
                    "AUDIT success",
                    extra={
                        "accion": nombre_accion,
                        "entidad": entidad,
                        "actor_id": actor_id,
                        "actor_name": actor_name,
                        "hechizo_id": None,
                        "usuario_id": actor_id,
                        "resultado": None,
                        "detalle": None,
                    },
                )
                return resultado
            except Exception as exc:
                logger.exception(
                    "AUDIT error",
                    extra={
                        "accion": nombre_accion,
                        "entidad": entidad,
                        "actor_id": actor_id,
                        "actor_name": actor_name,
                        "hechizo_id": None,
                        "usuario_id": actor_id,
                        "resultado": None,
                        "detalle": repr(exc),
                    },
                )
                raise

        return sync_wrapper

    return decorator