import time

from django.conf import settings
from django.db import connection


class InstanciaHeaderMiddleware:
    """Agrega a cada respuesta qué instancia EC2 la atendió.

    Sirve en la defensa para demostrar el balanceo de carga: al recargar la
    página, el encabezado X-Served-By (y el pie de página) va cambiando entre
    instancias de distintas zonas de disponibilidad.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response["X-Served-By"] = f"{settings.INSTANCE_ID} ({settings.INSTANCE_AZ})"
        return response


class MedicionMiddleware:
    """Mide cada petición y lo publica en encabezados HTTP.

    X-DB-Queries: cuántas consultas SQL hizo la página.
    Server-Timing: tiempo en la BD y tiempo total en Django (el navegador lo
    muestra en DevTools > Network > Timing).

    En la defensa: la primera visita después de un cambio hace las consultas;
    al recargar, los bloques salen de ElastiCache y X-DB-Queries baja a 0.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        medida = {"n": 0, "t": 0.0}

        def contar(execute, sql, params, many, context):
            inicio = time.perf_counter()
            try:
                return execute(sql, params, many, context)
            finally:
                medida["n"] += 1
                medida["t"] += time.perf_counter() - inicio

        inicio = time.perf_counter()
        with connection.execute_wrapper(contar):
            response = self.get_response(request)
        total = (time.perf_counter() - inicio) * 1000
        response["X-DB-Queries"] = str(medida["n"])
        response["Server-Timing"] = (
            f'db;desc="{medida["n"]} consultas SQL";dur={medida["t"] * 1000:.1f}, '
            f'app;desc="Django";dur={total:.1f}'
        )
        return response
