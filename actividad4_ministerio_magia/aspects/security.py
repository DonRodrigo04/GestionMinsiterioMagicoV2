from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, Iterable, Optional

from fastapi import HTTPException, status

from app.models import RolUsuario
from services.auth import Permiso, AuthService


def _extraer_usuario(kwargs: dict) -> Any:
    """
    Obtiene el usuario actual desde los argumentos nombrados
    usando las claves más habituales.
    """
    return kwargs.get("current_user") or kwargs.get("user")


def secured(
    roles: Optional[Iterable[RolUsuario]] = None,
    permisos: Optional[Iterable[Permiso]] = None,
) -> Callable:
    """
    Decorador AOP que realiza comprobaciones de seguridad antes de
    ejecutar la función, validando roles y permisos del usuario.
    """
    roles = set(roles or [])
    permisos = list(permisos or [])

    def decorator(func: Callable) -> Callable:
        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                usuario = _extraer_usuario(kwargs)
                if usuario is None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Usuario no autenticado.",
                    )

                if roles and usuario.rol not in roles:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="No tienes el rol necesario para realizar esta acción.",
                    )

                if permisos:
                    auth_service = AuthService(db=None)  # type: ignore[arg-type]
                    for p in permisos:
                        if not auth_service.usuario_tiene_permiso(usuario, p):
                            raise HTTPException(
                                status_code=status.HTTP_403_FORBIDDEN,
                                detail="No tienes los permisos necesarios para realizar esta acción.",
                            )

                return await func(*args, **kwargs)

            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            usuario = _extraer_usuario(kwargs)
            if usuario is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Usuario no autenticado.",
                )

            if roles and usuario.rol not in roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No tienes el rol necesario para realizar esta acción.",
                )

            if permisos:
                auth_service = AuthService(db=None)  # type: ignore[arg-type]
                for p in permisos:
                    if not auth_service.usuario_tiene_permiso(usuario, p):
                        raise HTTPException(
                            status_code=status.HTTP_403_FORBIDDEN,
                            detail="No tienes los permisos necesarios para realizar esta acción.",
                        )

            return func(*args, **kwargs)

        return sync_wrapper

    return decorator
