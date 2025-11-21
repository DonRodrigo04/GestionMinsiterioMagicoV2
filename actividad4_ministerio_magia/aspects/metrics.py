from __future__ import annotations

import asyncio
import functools
import time
from typing import Any, Callable, Optional

from services.metrics import get_metrics_service


def measure_latency(nombre_operacion: Optional[str] = None) -> Callable:
    """
    Decorador AOP que mide el tiempo de ejecución de una función
    y lo registra en MetricsService como latencia de operación.
    """
    def decorator(func: Callable) -> Callable:
        operacion = nombre_operacion or func.__name__

        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                metrics = get_metrics_service()
                inicio = time.perf_counter()
                try:
                    return await func(*args, **kwargs)
                finally:
                    fin = time.perf_counter()
                    metrics.observar_latencia(operacion, fin - inicio)

            return async_wrapper

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            metrics = get_metrics_service()
            inicio = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                fin = time.perf_counter()
                metrics.observar_latencia(operacion, fin - inicio)

        return sync_wrapper

    return decorator
