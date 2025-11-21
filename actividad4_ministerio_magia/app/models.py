# app/models.py

from __future__ import annotations

import enum
from typing import List, Optional

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    ForeignKey,
    DateTime,
    Enum,
    func,
)
from sqlalchemy.orm import relationship, Mapped

from services.db import Base


class RolUsuario(enum.Enum):
    AUROR = "AUROR"
    ADMIN = "ADMIN"
    MINISTER = "MINISTER"
    INVITADO = "INVITADO"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = Column(Integer, primary_key=True, index=True)
    username: Mapped[str] = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = Column(String(255), nullable=False)
    rol: Mapped[RolUsuario] = Column(
        Enum(RolUsuario, name="rol_usuario_enum"),
        nullable=False,
        default=RolUsuario.AUROR,
    )

    hechizos_creados: Mapped[List["Hechizo"]] = relationship(
        "Hechizo",
        back_populates="creador",
        cascade="all, delete-orphan",
    )

    eventos_magicos: Mapped[List["EventoMagico"]] = relationship(
        "EventoMagico",
        back_populates="usuario",
    )

    # Representación útil para logs y debugging.
    def __repr__(self) -> str:
        return f"Usuario(id={self.id!r}, username={self.username!r}, rol={self.rol.value!r})"


class Hechizo(Base):
    __tablename__ = "hechizos"

    id: Mapped[int] = Column(Integer, primary_key=True, index=True)
    nombre: Mapped[str] = Column(String(100), unique=True, nullable=False, index=True)
    descripcion: Mapped[str] = Column(Text, nullable=False)
    nivel_dificultad: Mapped[int] = Column(Integer, nullable=False)

    creador_id: Mapped[Optional[int]] = Column(
        Integer,
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    creador: Mapped[Optional[Usuario]] = relationship(
        "Usuario",
        back_populates="hechizos_creados",
    )

    eventos_magicos: Mapped[List["EventoMagico"]] = relationship(
        "EventoMagico",
        back_populates="hechizo",
        cascade="all, delete-orphan",
    )

    # Representación útil para logs y debugging.
    def __repr__(self) -> str:
        return (
            f"Hechizo(id={self.id!r}, nombre={self.nombre!r}, "
            f"nivel_dificultad={self.nivel_dificultad!r})"
        )


class EventoMagico(Base):
    __tablename__ = "eventos_magicos"

    id: Mapped[int] = Column(Integer, primary_key=True, index=True)

    hechizo_id: Mapped[int] = Column(
        Integer,
        ForeignKey("hechizos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    usuario_id: Mapped[int] = Column(
        Integer,
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    timestamp: Mapped[str] = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    resultado: Mapped[Optional[str]] = Column(String(100), nullable=True)
    detalle: Mapped[Optional[str]] = Column(Text, nullable=True)

    hechizo: Mapped[Hechizo] = relationship(
        "Hechizo",
        back_populates="eventos_magicos",
    )

    usuario: Mapped[Optional[Usuario]] = relationship(
        "Usuario",
        back_populates="eventos_magicos",
    )

    # Representación útil para logs y debugging.
    def __repr__(self) -> str:
        return (
            f"EventoMagico(id={self.id!r}, hechizo_id={self.hechizo_id!r}, "
            f"usuario_id={self.usuario_id!r}, timestamp={self.timestamp!r})"
        )
