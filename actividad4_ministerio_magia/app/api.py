from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.models import Usuario, RolUsuario
from app.schemas import (
    UsuarioCreate,
    UsuarioRead,
    LoginRequest,
    Token,
    HechizoCreate,
    HechizoUpdate,
    HechizoRead,
    HechizoList,
    EventoMagicoRead,
    EventoMagicoList,
)
from aspects.audit import audit_log
from aspects.metrics import measure_latency
from aspects.security import secured
from services.auth import (
    AuthService,
    get_auth_service,
    get_current_active_user,
    Permiso,
)
from services.db import get_db
from services.metrics import get_metrics_service
from services.spells import SpellService, get_spell_service

router = APIRouter()


auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/register", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED)
@measure_latency("registrar_usuario")
@audit_log(accion="registrar_usuario", entidad="Usuario")
async def registrar_usuario(
    data: UsuarioCreate,
    auth_service: AuthService = Depends(get_auth_service),
) -> UsuarioRead:
    """
    Registra un nuevo usuario en el sistema utilizando AuthService.
    """
    usuario = auth_service.crear_usuario(data)
    return UsuarioRead.from_orm(usuario)


@auth_router.post("/login", response_model=Token)
@measure_latency("login")
@audit_log(accion="login", entidad="Usuario")
async def login(
    data: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> Token:
    """
    Autentica a un usuario y devuelve un token JWT si las credenciales son correctas.
    """
    usuario = auth_service.authenticate_user(data.username, data.password)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Nombre de usuario o contraseña incorrectos.",
        )
    access_token = auth_service.create_access_token(
        {"sub": usuario.id, "username": usuario.username, "rol": usuario.rol.value}
    )
    return Token(access_token=access_token)


spells_router = APIRouter(prefix="/hechizos", tags=["hechizos"])


@spells_router.get("/", response_model=HechizoList)
@measure_latency("listar_hechizos")
@audit_log(accion="listar_hechizos", entidad="Hechizo")
async def listar_hechizos(
    skip: int = 0,
    limit: int = 100,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> HechizoList:
    """
    Devuelve una lista paginada de hechizos disponibles para el usuario autenticado.
    """
    hechizos, total = spell_service.listar_hechizos(skip=skip, limit=limit)
    return HechizoList(items=[HechizoRead.from_orm(h) for h in hechizos], total=total)


@spells_router.get("/{hechizo_id}", response_model=HechizoRead)
@measure_latency("obtener_hechizo")
@audit_log(accion="obtener_hechizo", entidad="Hechizo")
async def obtener_hechizo(
    hechizo_id: int,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> HechizoRead:
    """
    Obtiene la información detallada de un hechizo concreto.
    """
    hechizo = spell_service.obtener_hechizo_por_id(hechizo_id)
    return HechizoRead.from_orm(hechizo)


@spells_router.post("/", response_model=HechizoRead, status_code=status.HTTP_201_CREATED)
@measure_latency("crear_hechizo")
@audit_log(accion="crear_hechizo", entidad="Hechizo")
@secured(permisos=[Permiso.GESTION_HECHIZOS])
async def crear_hechizo(
    data: HechizoCreate,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> HechizoRead:
    """
    Crea un nuevo hechizo y lo asocia al usuario actual como creador.
    """
    hechizo = spell_service.crear_hechizo(data, creador=current_user)
    return HechizoRead.from_orm(hechizo)


@spells_router.put("/{hechizo_id}", response_model=HechizoRead)
@measure_latency("actualizar_hechizo")
@audit_log(accion="actualizar_hechizo", entidad="Hechizo")
@secured(permisos=[Permiso.GESTION_HECHIZOS])
async def actualizar_hechizo(
    hechizo_id: int,
    data: HechizoUpdate,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> HechizoRead:
    """
    Actualiza los datos de un hechizo existente.
    """
    hechizo = spell_service.obtener_hechizo_por_id(hechizo_id)
    hechizo = spell_service.actualizar_hechizo(hechizo, data)
    return HechizoRead.from_orm(hechizo)


@spells_router.delete("/{hechizo_id}", status_code=status.HTTP_204_NO_CONTENT)
@measure_latency("borrar_hechizo")
@audit_log(accion="borrar_hechizo", entidad="Hechizo")
@secured(permisos=[Permiso.GESTION_HECHIZOS])
async def borrar_hechizo(
    hechizo_id: int,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> None:
    """
    Elimina un hechizo del sistema.
    """
    hechizo = spell_service.obtener_hechizo_por_id(hechizo_id)
    spell_service.borrar_hechizo(hechizo)
    return


@spells_router.post("/{hechizo_id}/lanzar", response_model=EventoMagicoRead)
@measure_latency("lanzar_hechizo")
@audit_log(accion="lanzar_hechizo", entidad="EventoMagico")
@secured(permisos=[Permiso.LANZAR_HECHIZO])
async def lanzar_hechizo(
    hechizo_id: int,
    resultado: str = "OK",
    detalle: str = "",
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> EventoMagicoRead:
    """
    Ejecuta un hechizo concreto creando un evento mágico y registrando
    auditoría y métricas asociadas.
    """
    hechizo = spell_service.obtener_hechizo_por_id(hechizo_id)
    evento = spell_service.lanzar_hechizo(
        hechizo=hechizo,
        usuario=current_user,
        resultado=resultado,
        detalle=detalle,
    )
    return EventoMagicoRead.from_orm(evento)


eventos_router = APIRouter(prefix="/eventos", tags=["eventos"])


@eventos_router.get("/", response_model=EventoMagicoList)
@measure_latency("listar_eventos_magicos")
@audit_log(accion="listar_eventos_magicos", entidad="EventoMagico")
@secured(roles=[RolUsuario.ADMIN, RolUsuario.MINISTER])
async def listar_eventos_magicos(
    skip: int = 0,
    limit: int = 100,
    spell_service: SpellService = Depends(get_spell_service),
    current_user: Usuario = Depends(get_current_active_user),
) -> EventoMagicoList:
    """
    Devuelve una lista paginada de eventos mágicos registrados en el sistema.
    """
    eventos, total = spell_service.listar_eventos_magicos(skip=skip, limit=limit)
    return EventoMagicoList(items=[EventoMagicoRead.from_orm(e) for e in eventos], total=total)


metrics_router = APIRouter(prefix="/metrics", tags=["metrics"])


@metrics_router.get("/estadisticas")
@measure_latency("obtener_estadisticas_metricas")
async def obtener_estadisticas_metricas() -> dict:
    """
    Devuelve un resumen de estadísticas del sistema, incluyendo eventos
    por hechizo y uso de CPU y memoria.
    """
    metrics = get_metrics_service()
    return metrics.obtener_estadisticas()


@metrics_router.get("/prometheus")
async def prometheus_metrics() -> Response:
    """
    Expone las métricas en formato Prometheus para ser consumidas por
    un servidor de monitorización.
    """
    metrics = get_metrics_service()
    payload = metrics.generar_exposicion_prometheus()
    return Response(content=payload, media_type="text/plain; version=0.0.4; charset=utf-8")


router.include_router(auth_router)
router.include_router(spells_router)
router.include_router(eventos_router)
router.include_router(metrics_router)
