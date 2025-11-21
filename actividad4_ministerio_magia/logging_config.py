import logging
import logging.config
import os


def configure_logging() -> None:
    """
    Configura el sistema de logging de la aplicación usando logging.config.dictConfig
    con formato estructurado y salida tanto a consola como a fichero.
    """
    log_level = os.getenv("LOG_LEVEL", "INFO")
    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)

    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "structured": {
                "format": (
                    "%(asctime)s "
                    "%(levelname)s "
                    "logger=%(name)s "
                    "message=%(message)s "
                    "accion=%(accion)s "
                    "entidad=%(entidad)s "
                    "actor_id=%(actor_id)s "
                    "actor_name=%(actor_name)s "
                    "hechizo_id=%(hechizo_id)s "
                    "usuario_id=%(usuario_id)s "
                    "resultado=%(resultado)s "
                    "detalle=%(detalle)s "
                )
            },
            "simple": {
                "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": log_level,
                "formatter": "structured",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": log_level,
                "formatter": "structured",
                "filename": os.path.join(log_dir, "ministerio_magia.log"),
                "maxBytes": 5 * 1024 * 1024,
                "backupCount": 5,
                "encoding": "utf8",
            },
        },
        "loggers": {
            "ministerio_magia": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
            "ministerio_magia.auth": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
            "ministerio_magia.audit": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
            "ministerio_magia.metrics": {
                "handlers": ["console", "file"],
                "level": log_level,
                "propagate": False,
            },
        },
        "root": {
            "handlers": ["console"],
            "level": log_level,
        },
    }

    logging.config.dictConfig(config)
