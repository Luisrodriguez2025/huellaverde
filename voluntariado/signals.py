"""Cuando cambian los datos públicos, se invalida la caché por bloques."""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from . import cache_bloques
from .models import Actividad, Certificado, Inscripcion, ResultadoImpacto


@receiver([post_save, post_delete], sender=Actividad)
@receiver([post_save, post_delete], sender=Inscripcion)
@receiver([post_save, post_delete], sender=ResultadoImpacto)
@receiver([post_save, post_delete], sender=Certificado)
def contenido_cambio(sender, **kwargs):
    cache_bloques.invalidar()
