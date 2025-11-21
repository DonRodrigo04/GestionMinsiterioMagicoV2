# app/schemas.py

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict

from app.models import RolUsuario


class UsuarioBase(BaseModel):
    username: str = Field(..., max_length=50)
    rol: Optional[RolUsuario] = Field(default=None)


class UsuarioCreate(UsuarioBase):
    password: str = Field(..., min_length=6)


class UsuarioUpdate(BaseModel):
    username: Optional[str] = Field(default=None, max_length=50)
    password: Optional[str] = Field(default=None, min_length=6)
    rol: Optional[RolUsuario] = Field(default=None)


class UsuarioRead(UsuarioBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class HechizoBase(BaseModel):
    nombre: str = Field(..., max_length=100)
    descripcion: str
    nivel_dificultad: int = Field(..., ge=1, le=10)


class HechizoCreate(HechizoBase):
    creador_id: Optional[int] = None


class HechizoUpdate(BaseModel):
    nombre: Optional[str] = Field(default=None, max_length=100)
    descripcion: Optional[str] = None
    nivel_dificultad: Optional[int] = Field(default=None, ge=1, le=10)


class HechizoRead(HechizoBase):
    id: int
    creador_id: Optional[int] = None
    creador: Optional[UsuarioRead] = None

    model_config = ConfigDict(from_attributes=True)


class EventoMagicoBase(BaseModel):
    resultado: Optional[str] = Field(default=None, max_length=100)
    detalle: Optional[str] = None


class EventoMagicoCreate(EventoMagicoBase):
    hechizo_id: int
    usuario_id: Optional[int] = None


class EventoMagicoRead(EventoMagicoBase):
    id: int
    hechizo_id: int
    usuario_id: Optional[int] = None
    timestamp: datetime
    hechizo: Optional[HechizoRead] = None
    usuario: Optional[UsuarioRead] = None

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None
    rol: Optional[RolUsuario] = None


class HechizoList(BaseModel):
    items: List[HechizoRead]
    total: int

    model_config = ConfigDict(from_attributes=True)


class EventoMagicoList(BaseModel):
    items: List[EventoMagicoRead]
    total: int

    model_config = ConfigDict(from_attributes=True)
