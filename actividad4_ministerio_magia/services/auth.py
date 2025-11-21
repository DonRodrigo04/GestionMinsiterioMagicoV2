from __future__ import annotations

import enum
import logging
import os
from datetime import datetime, timedelta
from typing import Optional, List, Set

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Usuario, RolUsuario
from app.schemas import TokenData, UsuarioCreate
from services.db import get_db

logger = logging.getLogger("ministerio_magia.auth")

SECRET_KEY = os.getenv("SECRET_KEY", "change_me_ministerio_magia_secret")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


class Permiso(str, enum.Enum):
    GESTION_HECHIZOS = "gestion_hechizos"
    LANZAR_HECHIZO = "lanzar_hechizo"
    VER_METRICAS = "ver_metricas"
    ADMINISTRAR_USUARIOS = "administrar_usuarios"


PERMISOS_POR_ROL = {
    RolUsuario.ADMIN: {
        Permiso.GESTION_HECHIZOS,
        Permiso.LANZAR_HECHIZO,
        Permiso.VER_METRICAS,
        Permiso.ADMINISTRAR_USUARIOS,
    },
    RolUsuario.MINISTER: {
        Permiso.GESTION_HECHIZOS,
        Permiso.LANZAR_HECHIZO,
        Permiso.VER_METRICAS,
    },
    RolUsuario.AUROR: {
        Permiso.LANZAR_HECHIZO,
    },
    RolUsuario.INVITADO: set(),
}


class AuthService:
    def __init__(self, db: Session) -> None:
        """
        Crea un servicio de autenticación que gestiona usuarios,
        credenciales y generación de tokens JWT.
        """
        self.db = db

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verifica que una contraseña en texto plano coincide con su hash almacenado.
        """
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        """
        Genera un hash seguro a partir de una contraseña en texto plano.
        """
        return pwd_context.hash(password)

    def get_usuario_by_username(self, username: str) -> Optional[Usuario]:
        """
        Obtiene un usuario por su nombre de usuario o devuelve None si no existe.
        """
        stmt = select(Usuario).where(Usuario.username == username)
        result = self.db.execute(stmt).scalars().first()
        return result

    def crear_usuario(self, data: UsuarioCreate, rol: Optional[RolUsuario] = None) -> Usuario:
        """
        Crea un nuevo usuario con contraseña hasheada y rol opcional,
        lanzando un error si el nombre de usuario ya está registrado.
        """
        existente = self.get_usuario_by_username(data.username)
        if existente is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nombre de usuario ya está en uso.",
            )

        rol_final = rol or data.rol or RolUsuario.AUROR
        usuario = Usuario(
            username=data.username,
            hashed_password=self.get_password_hash(data.password),
            rol=rol_final,
        )
        self.db.add(usuario)
        self.db.flush()
        logger.info(
            "Usuario creado",
            extra={"usuario_id": usuario.id, "username": usuario.username, "rol": usuario.rol.value},
        )
        return usuario

    def authenticate_user(self, username: str, password: str) -> Optional[Usuario]:
        """
        Autentica un usuario verificando sus credenciales;
        devuelve el usuario si son válidas o None en caso contrario.
        """
        usuario = self.get_usuario_by_username(username)
        if usuario is None:
            logger.warning(
                "Intento de login con usuario inexistente",
                extra={"username": username},
            )
            return None
        if not self.verify_password(password, usuario.hashed_password):
            logger.warning(
                "Intento de login con contraseña incorrecta",
                extra={"username": username, "usuario_id": usuario.id},
            )
            return None
        logger.info(
            "Login correcto",
            extra={"usuario_id": usuario.id, "username": usuario.username},
        )
        return usuario

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        Crea un token JWT firmando los datos indicados y estableciendo
        una fecha de expiración.
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    def get_permisos_usuario(self, usuario: Usuario) -> Set[Permiso]:
        """
        Devuelve el conjunto de permisos asociados al rol del usuario.
        """
        return PERMISOS_POR_ROL.get(usuario.rol, set())

    def usuario_tiene_permiso(self, usuario: Usuario, permiso: Permiso) -> bool:
        """
        Indica si un usuario tiene un permiso concreto.
        """
        return permiso in self.get_permisos_usuario(usuario)

    def usuario_tiene_permisos(self, usuario: Usuario, permisos: List[Permiso]) -> bool:
        """
        Indica si un usuario posee todos los permisos indicados.
        """
        permisos_usuario = self.get_permisos_usuario(usuario)
        return all(p in permisos_usuario for p in permisos)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    """
    Factoría para inyectar AuthService mediante FastAPI Depends.
    """
    return AuthService(db)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Dependencia de FastAPI que obtiene el usuario actual a partir
    del token JWT recibido en la cabecera Authorization.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: Optional[int] = payload.get("sub")
        username: Optional[str] = payload.get("username")
        rol_str: Optional[str] = payload.get("rol")
        if user_id is None or username is None or rol_str is None:
            raise credentials_exception
        token_data = TokenData(user_id=user_id, username=username)
    except JWTError:
        raise credentials_exception

    stmt = select(Usuario).where(Usuario.id == token_data.user_id)
    usuario = db.execute(stmt).scalars().first()
    if usuario is None:
        raise credentials_exception
    return usuario


async def get_current_active_user(
    current_user: Usuario = Depends(get_current_user),
) -> Usuario:
    """
    Dependencia de FastAPI que permite aplicar lógica adicional sobre
    el usuario autenticado antes de exponerlo a los endpoints.
    """
    return current_user
