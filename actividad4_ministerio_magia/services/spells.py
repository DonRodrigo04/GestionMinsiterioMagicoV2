from __future__ import annotations

from typing import List, Optional, Tuple

from fastapi import HTTPException, status, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import Hechizo, Usuario, EventoMagico
from app.schemas import HechizoCreate, HechizoUpdate
from services.audit import AuditService    
from services.db import get_db              
from services.metrics import get_metrics_service

class SpellService:
    def __init__(self, db: Session, audit_service: Optional[AuditService] = None) -> None:
        """
        Crea un servicio de hechizos que gestiona la creación, actualización,
        eliminación y ejecución de hechizos, integrando auditoría y métricas.
        """
        self.db = db
        self.audit_service = audit_service or AuditService(db)

    def listar_hechizos(self, skip: int = 0, limit: int = 100) -> Tuple[List[Hechizo], int]:
        """
        Devuelve una lista paginada de hechizos junto con el total disponible.
        """
        stmt = select(Hechizo).offset(skip).limit(limit)
        hechizos = self.db.execute(stmt).scalars().all()

        total_stmt = select(func.count()).select_from(Hechizo)
        total = self.db.execute(total_stmt).scalar_one()

        return hechizos, total

    def obtener_hechizo_por_id(self, hechizo_id: int) -> Hechizo:
        """
        Obtiene un hechizo por su identificador o lanza un error 404 si no existe.
        """
        stmt = select(Hechizo).where(Hechizo.id == hechizo_id)
        hechizo = self.db.execute(stmt).scalars().first()
        if hechizo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Hechizo no encontrado.",
            )
        return hechizo

    def crear_hechizo(self, data: HechizoCreate, creador: Optional[Usuario]) -> Hechizo:
        """
        Crea un nuevo hechizo asignando, si existe, el usuario creador.
        """
        stmt = select(Hechizo).where(Hechizo.nombre == data.nombre)
        existente = self.db.execute(stmt).scalars().first()
        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe un hechizo con ese nombre.",
            )

        hechizo = Hechizo(
            nombre=data.nombre,
            descripcion=data.descripcion,
            nivel_dificultad=data.nivel_dificultad,
            creador_id=data.creador_id or (creador.id if creador is not None else None),
        )
        self.db.add(hechizo)
        self.db.commit()
        self.db.refresh(hechizo)
        return hechizo

    def actualizar_hechizo(self, hechizo: Hechizo, data: HechizoUpdate) -> Hechizo:
        """
        Actualiza los campos de un hechizo existente y devuelve la versión persistida.
        """
        if data.nombre is not None:
            hechizo.nombre = data.nombre
        if data.descripcion is not None:
            hechizo.descripcion = data.descripcion
        if data.nivel_dificultad is not None:
            hechizo.nivel_dificultad = data.nivel_dificultad

        self.db.add(hechizo)
        self.db.commit()
        self.db.refresh(hechizo)
        return hechizo

    def borrar_hechizo(self, hechizo: Hechizo) -> None:
        """
        Elimina un hechizo de la base de datos.
        """
        self.db.delete(hechizo)
        self.db.commit()

    def lanzar_hechizo(
        self,
        hechizo: Hechizo,
        usuario: Optional[Usuario],
        resultado: Optional[str] = None,
        detalle: Optional[str] = None,
    ) -> EventoMagico:
        """
        Ejecuta un hechizo creando un evento mágico asociado, registrando
        la auditoría y actualizando las métricas por tipo de hechizo.
        """
        evento = self.audit_service.log_evento_desde_objetos(
            hechizo=hechizo,
            usuario=usuario,
            resultado=resultado,
            detalle=detalle,
        )
        if evento is None:
            evento = EventoMagico(
                hechizo_id=hechizo.id,
                usuario_id=usuario.id if usuario is not None else None,
                resultado=resultado,
                detalle=detalle,
            )
            self.db.add(evento)
            self.db.flush()

        metrics = get_metrics_service()
        metrics.incrementar_evento_hechizo(hechizo.nombre)

        self.db.commit()
        self.db.refresh(evento)
        return evento

    def listar_eventos_magicos(self, skip: int = 0, limit: int = 100) -> Tuple[List[EventoMagico], int]:
        """
        Devuelve una lista paginada de eventos mágicos junto con el total disponible.
        """
        stmt = select(EventoMagico).order_by(EventoMagico.timestamp.desc()).offset(skip).limit(limit)
        eventos = self.db.execute(stmt).scalars().all()

        total_stmt = select(func.count()).select_from(EventoMagico)
        total = self.db.execute(total_stmt).scalar_one()

        return eventos, total


def get_spell_service(db: Session = Depends(get_db)) -> SpellService:
    """
    Factoría para inyectar SpellService mediante FastAPI Depends.
    """
    audit_service = AuditService(db)
    return SpellService(db=db, audit_service=audit_service)
