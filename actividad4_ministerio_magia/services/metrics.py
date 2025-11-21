from __future__ import annotations

import logging
from typing import Dict, Any

import psutil
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest

logger = logging.getLogger("ministerio_magia.metrics")

registry = CollectorRegistry()

EVENTOS_POR_HECHIZO = Counter(
    "eventos_magicos_total",
    "Eventos mágicos procesados por tipo de hechizo",
    ["hechizo"],
    registry=registry,
)

LATENCIA_OPERACIONES = Histogram(
    "operacion_magica_latencia_segundos",
    "Latencia de operaciones mágicas en segundos",
    ["operacion"],
    registry=registry,
)

CPU_USAGE = Gauge(
    "ministerio_magia_cpu_porcentaje",
    "Porcentaje de uso de CPU del sistema",
    registry=registry,
)

MEMORY_USAGE = Gauge(
    "ministerio_magia_memoria_porcentaje",
    "Porcentaje de uso de memoria del sistema",
    registry=registry,
)


class MetricsService:
    def __init__(self) -> None:
        """
        Crea un servicio de métricas que combina Prometheus y un
        pequeño almacén en memoria para estadísticas rápidas.
        """
        self._eventos_por_hechizo_cache: Dict[str, int] = {}

    def incrementar_evento_hechizo(self, nombre_hechizo: str) -> None:
        """
        Incrementa el contador de eventos mágicos para un hechizo
        concreto tanto en Prometheus como en la caché local.
        """
        EVENTOS_POR_HECHIZO.labels(hechizo=nombre_hechizo).inc()
        self._eventos_por_hechizo_cache[nombre_hechizo] = (
            self._eventos_por_hechizo_cache.get(nombre_hechizo, 0) + 1
        )
        logger.info(
            "Evento mágico contabilizado",
            extra={"hechizo": nombre_hechizo, "total": self._eventos_por_hechizo_cache[nombre_hechizo]},
        )

    def observar_latencia(self, operacion: str, segundos: float) -> None:
        """
        Registra la latencia de una operación mágica en segundos.
        """
        LATENCIA_OPERACIONES.labels(operacion=operacion).observe(segundos)

    def actualizar_metricas_sistema(self) -> None:
        """
        Actualiza las métricas de CPU y memoria a partir de psutil.
        """
        cpu = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory().percent
        CPU_USAGE.set(cpu)
        MEMORY_USAGE.set(mem)
        logger.debug(
            "Métricas de sistema actualizadas",
            extra={"cpu_percent": cpu, "memory_percent": mem},
        )

    def obtener_estadisticas(self) -> Dict[str, Any]:
        """
        Devuelve un resumen de estadísticas actuales para ser
        expuesto fácilmente por una API.
        """
        self.actualizar_metricas_sistema()
        return {
            "eventos_por_hechizo": dict(self._eventos_por_hechizo_cache),
            "cpu_percent": CPU_USAGE._value.get(),  # type: ignore[attr-defined]
            "memory_percent": MEMORY_USAGE._value.get(),  # type: ignore[attr-defined]
        }

    def generar_exposicion_prometheus(self) -> bytes:
        """
        Genera el payload en formato Prometheus para ser expuesto
        en un endpoint /metrics.
        """
        return generate_latest(registry)


_METRICS_SERVICE: MetricsService | None = None


def get_metrics_service() -> MetricsService:
    """
    Factoría que devuelve la instancia singleton de MetricsService.
    """
        # NOTE: indentation fix in final message
    global _METRICS_SERVICE
    if _METRICS_SERVICE is None:
        _METRICS_SERVICE = MetricsService()
    return _METRICS_SERVICE
