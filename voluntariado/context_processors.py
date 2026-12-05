from django.conf import settings
from django.utils.functional import SimpleLazyObject

from . import cache_bloques


def sitio(request):
    return {
        "INSTANCE_ID": settings.INSTANCE_ID,
        "INSTANCE_AZ": settings.INSTANCE_AZ,
        "SITE_URL": settings.SITE_URL,
        # Versión del contenido para las claves de los bloques en caché.
        # Es perezosa: solo se lee de la caché si la plantilla usa {% cache %}.
        "CACHE_VERSION": SimpleLazyObject(lambda: str(cache_bloques.version())),
        "CACHE_BACKEND": settings.CACHE_DESCRIPCION,
    }
