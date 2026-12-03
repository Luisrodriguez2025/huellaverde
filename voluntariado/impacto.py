"""Indicadores de impacto ambiental, calculados una vez y guardados en caché."""
from django.core.cache import cache
from django.db.models import Count, Sum

from .models import Actividad, Inscripcion, ODS_POR_TIPO, ResultadoImpacto, TipoActividad

CLAVE = "impacto:resumen:v1"
DURACION = 120  # segundos


def resumen(usar_cache=True):
    if usar_cache:
        datos = cache.get(CLAVE)
        if datos is not None:
            return datos

    r = ResultadoImpacto.objects.aggregate(
        basura=Sum("basura_kg"), reciclable=Sum("reciclable_kg"), arboles=Sum("arboles"), metros=Sum("metros_limpios")
    )
    validadas = Inscripcion.objects.filter(validada=True)
    por_tipo = []
    for valor, nombre in TipoActividad.choices:
        acts = Actividad.objects.filter(tipo=valor)
        por_tipo.append(
            {
                "tipo": valor,
                "nombre": nombre,
                "ods": ODS_POR_TIPO[valor],
                "actividades": acts.count(),
                "horas": float(validadas.filter(actividad__tipo=valor).aggregate(h=Sum("horas_validadas"))["h"] or 0),
                "voluntarios": validadas.filter(actividad__tipo=valor).values("voluntario").distinct().count(),
            }
        )
    datos = {
        "actividades_realizadas": Actividad.objects.filter(estado=Actividad.Estado.CERRADA).count(),
        "actividades_publicadas": Actividad.objects.filter(estado=Actividad.Estado.PUBLICADA).count(),
        "voluntarios": validadas.values("voluntario").distinct().count(),
        "horas_validadas": float(validadas.aggregate(h=Sum("horas_validadas"))["h"] or 0),
        "certificados": validadas.filter(certificado__isnull=False).count(),
        "basura_kg": float(r["basura"] or 0),
        "reciclable_kg": float(r["reciclable"] or 0),
        "arboles": r["arboles"] or 0,
        "metros_limpios": r["metros"] or 0,
        "organizaciones": Actividad.objects.values("organizacion").annotate(n=Count("id")).count(),
        "por_tipo": por_tipo,
    }
    cache.set(CLAVE, datos, DURACION)
    return datos


def invalidar():
    cache.delete(CLAVE)
