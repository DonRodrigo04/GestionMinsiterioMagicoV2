from __future__ import annotations

from typing import Optional

from fastapi import Depends
from sqlalchemy.orm import Session

from services.auth import AuthService
from services.audit import AuditService
from services.db import get_db
from services.metrics import MetricsService, get_metrics_service
from services.spells import SpellService


class ServiceFactory:
    def __init__(self, db: Session) -> None:
        """
        Crea una fábrica de servicios que centraliza la creación y
        reutilización de instancias relacionadas con la capa de negocio.
        """
        self.db = db
        self._auth_service: Optional[AuthService] = None
        self._audit_service: Optional[AuditService] = None
        self._spell_service: Optional[SpellService] = None
        self._metrics_service: Optional[MetricsService] = None

    def get_auth_service(self) -> AuthService:
        """
        Devuelve una instancia de AuthService reutilizada para la sesión actual.
        """
        if self._auth_service is None:
            self._auth_service = AuthService(self.db)
        return self._auth_service

    def get_audit_service(self) -> AuditService:
        """
        Devuelve una instancia de AuditService reutilizada para la sesión actual.
        """
        if self._audit_service is None:
            self._audit_service = AuditService(self.db)
        return self._audit_service

    def get_spell_service(self) -> SpellService:
        """
        Devuelve una instancia de SpellService reutilizada para la sesión actual.
        """
        if self._spell_service is None:
            audit_service = self.get_audit_service()
            self._spell_service = SpellService(db=self.db, audit_service=audit_service)
        return self._spell_service

    def get_metrics_service(self) -> MetricsService:
        """
        Devuelve la instancia global de MetricsService utilizada por toda la aplicación.
        """
        if self._metrics_service is None:
            self._metrics_service = get_metrics_service()
        return self._metrics_service


def get_service_factory(db: Session = Depends(get_db)) -> ServiceFactory:
    """
    Dependencia de FastAPI que inyecta una instancia de ServiceFactory por petición.
    """
    return ServiceFactory(db)
