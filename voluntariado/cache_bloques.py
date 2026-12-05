"""Caché por bloques (fragmentos) con invalidación por versión.

Idea para la defensa
--------------------
No guardamos la página completa en caché: la barra de navegación muestra el
nombre del usuario, el formulario lleva su token CSRF y el pie dice qué
servidor respondió. Si se guardara la página entera, otro visitante vería
datos ajenos. Por eso se guardan solo los *bloques* que son iguales para
todos (indicadores de impacto, lista de actividades, puntos del mapa, tabla
por ODS) y el resto se arma en cada petición.

Todos los bloques llevan en su clave un número de versión. Cuando una ONG
publica, edita o cierra una actividad, o un estudiante se inscribe o marca
asistencia, una señal sube la versión (``invalidar``) y la siguiente visita
regenera los bloques con datos frescos. No hay que borrar clave por clave.

Dónde vive la caché
-------------------
En AWS es Amazon ElastiCache (Valkey, compatible con Redis): memoria RAM
compartida por todas las instancias del grupo de autoescalado, así un bloque
calculado por un servidor lo aprovechan los demás. En local, la misma lógica
usa la caché configurada en ``settings.CACHES``.
"""
import time

from django.core.cache import cache

CLAVE_VERSION = "contenido:version"
DURACION_BLOQUES = 600  # segundos; la versión invalida antes si algo cambia


def version():
    """Versión vigente del contenido público (una lectura en memoria)."""
    v = cache.get(CLAVE_VERSION)
    if v is None:
        # Si la clave se perdió (reinicio de la caché) se arranca con la hora
        # en milisegundos, así nunca se reutiliza un bloque viejo.
        cache.add(CLAVE_VERSION, int(time.time() * 1000), None)
        v = cache.get(CLAVE_VERSION) or "sin-cache"
    return v


def invalidar():
    """Sube la versión: todos los bloques quedan obsoletos de una vez."""
    try:
        cache.incr(CLAVE_VERSION)
    except ValueError:  # la clave no existía todavía
        cache.set(CLAVE_VERSION, int(time.time() * 1000), None)


def obtener(nombre, calcular, *partes, duracion=DURACION_BLOQUES):
    """Caché de *resultados de consultas*: devuelve el valor guardado o lo
    calcula (consulta a la base de datos) y lo guarda para los siguientes."""
    clave = ":".join(["datos", nombre, str(version()), *[str(p) for p in partes]])
    valor = cache.get(clave)
    if valor is None:
        valor = calcular()
        cache.set(clave, valor, duracion)
    return valor
