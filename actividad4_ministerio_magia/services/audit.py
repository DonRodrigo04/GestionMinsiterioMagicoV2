# services/audit.py
from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.models import EventoMagico, Hechizo, Usuario

logger = logging.getLogger("ministerio_magia.audit")


class AuditService:
    def __init__(self, db: Optional[Session] = None) -> None:
        """
        Crea un servicio de auditoría que puede usar base de datos y logging.
        Si db es None, solo se registrará en logs.
        """
        self.db = db

    def log_evento_magico(
        self,
        hechizo_id: int,
        usuario_id: Optional[int] = None,
        resultado: Optional[str] = None,
        detalle: Optional[str] = None,
    ) -> Optional[EventoMagico]:
        """
        Registra un EventoMagico en la base de datos si hay sesión disponible
        y siempre escribe una entrada de log con la información del evento.
        """
        logger.info(
            "Evento mágico registrado",
            extra={
                "hechizo_id": hechizo_id,
                "usuario_id": usuario_id,
                "resultado": resultado,
                "detalle": detalle,
                "accion": "evento_magico",
                "entidad": "EventoMagico",
                "actor_id": usuario_id,
                "actor_name": None,
            },
        )

        if self.db is None:
            return None

        evento = EventoMagico(
            hechizo_id=hechizo_id,
            usuario_id=usuario_id,
            resultado=resultado,
            detalle=detalle,
        )
        self.db.add(evento)
        self.db.flush()
        return evento

    def log_evento_desde_objetos(
        self,
        hechizo: Hechizo,
        usuario: Optional[Usuario] = None,
        resultado: Optional[str] = None,
        detalle: Optional[str] = None,
    ) -> Optional[EventoMagico]:
        """
        Registra un evento mágico usando instancias de Hechizo y Usuario
        en lugar de identificadores numéricos.
        """
        usuario_id = usuario.id if usuario is not None else None
        return self.log_evento_magico(
            hechizo_id=hechizo.id,
            usuario_id=usuario_id,
            resultado=resultado,
            detalle=detalle,
        )

    def log_accion_generica(
        self,
        actor_id: Optional[int],
        accion: str,
        entidad: Optional[str] = None,
        entidad_id: Optional[int] = None,
        detalle: Optional[str] = None,
    ) -> None:
        """
        Registra en logs una acción genérica realizada por un usuario,
        sin crear un registro específico en la base de datos.
        """
        logger.info(
            "Acción auditada",
            extra={
                "actor_id": actor_id,
                "accion": accion,
                "entidad": entidad,
                "entidad_id": entidad_id,
                "detalle": detalle,
                "hechizo_id": None,
                "usuario_id": actor_id,
                "resultado": None,
            },
        )