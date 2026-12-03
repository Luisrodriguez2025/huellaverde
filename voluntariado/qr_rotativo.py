"""QR de asistencia que cambia cada N segundos.

Funciona igual que los códigos de una app autenticadora (TOTP):

    token = HMAC-SHA256(secreto_de_la_actividad, id_actividad + número_de_ventana)

donde número_de_ventana = segundos_desde_1970 // 30. El servidor no guarda los
tokens: los recalcula para comprobarlos. Como el token caduca en segundos, una
foto del QR enviada por WhatsApp deja de servir casi de inmediato.
"""
import hashlib
import hmac
import time

from django.conf import settings


def ventana_actual(ahora=None):
    return int((ahora or time.time()) // settings.QR_VENTANA_SEGUNDOS)


def generar_token(actividad, ventana=None):
    ventana = ventana_actual() if ventana is None else ventana
    mensaje = f"{actividad.pk}:{ventana}".encode()
    digest = hmac.new(actividad.secreto_qr.encode(), mensaje, hashlib.sha256).hexdigest()
    return digest[:16]


def token_valido(actividad, token, tolerancia=1):
    """Acepta la ventana actual y la anterior (el estudiante pudo tardar
    unos segundos entre escanear y confirmar)."""
    actual = ventana_actual()
    for v in range(actual - tolerancia, actual + 1):
        if hmac.compare_digest(generar_token(actividad, v), token or ""):
            return True
    return False


def segundos_restantes(ahora=None):
    ahora = ahora or time.time()
    n = settings.QR_VENTANA_SEGUNDOS
    return int(n - (ahora % n))
