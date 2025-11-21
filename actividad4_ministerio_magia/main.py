from fastapi import FastAPI

from app.api import router as api_router
from logging_config import configure_logging
from services.db import init_db

def create_app() -> FastAPI:
    """
    Crea y configura la aplicación FastAPI, incluyendo rutas y eventos de ciclo de vida.
    """
    configure_logging()

    app = FastAPI(
        title="Ministerio de Magia API",
        version="1.0.0",
        description="Sistema modular para gestión de hechizos, auditoría y métricas.",
    )

    app.include_router(api_router)

    @app.on_event("startup")
    def on_startup() -> None:
        """
        Maneja el evento de arranque de la aplicación inicializando la base de datos.
        """
        init_db()

    @app.get("/")
    def root() -> dict:
        """
        Devuelve información básica sobre el estado de la API.
        """
        return {"message": "Ministerio de Magia en línea"}

    @app.get("/health")
    def health() -> dict:
        """
        Devuelve el estado de salud de la API para comprobaciones automáticas.
        """
        return {"status": "ok"}

    return app


app = create_app()
