from django.conf import settings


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
