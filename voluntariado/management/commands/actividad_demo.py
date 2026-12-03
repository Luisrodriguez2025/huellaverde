"""Crea (o renueva) una actividad que está ocurriendo AHORA en el lugar de la
defensa, para demostrar en vivo el registro de asistencia con QR.

    python manage.py actividad_demo --lat 13.6766 --lng -89.2530 --lugar "Aula de la defensa"
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from cuentas.models import Organizacion
from voluntariado import impacto
from voluntariado.models import Actividad, TipoActividad

TITULO = "Demostración en vivo: taller de reciclaje"


class Command(BaseCommand):
    help = "Crea una actividad en curso para la demostración en vivo."

    def add_arguments(self, parser):
        parser.add_argument("--lat", type=float, default=13.6766)
        parser.add_argument("--lng", type=float, default=-89.2530)
        parser.add_argument("--lugar", default="Campus universitario, Antiguo Cuscatlán")

    def handle(self, *args, lat, lng, lugar, **opts):
        ong = Organizacion.objects.filter(verificada=True).order_by("pk").last()
        ahora = timezone.now()
        act, _ = Actividad.objects.update_or_create(
            titulo=TITULO,
            defaults=dict(
                organizacion=ong, tipo=TipoActividad.EDUCACION, lugar=lugar, departamento="La Libertad",
                descripcion="Actividad creada para demostrar el registro de asistencia con QR rotativo.",
                inicio=ahora - timedelta(minutes=30), fin=ahora + timedelta(hours=4),
                latitud=lat, longitud=lng, radio_metros=500, cupo=50, horas=Decimal(2),
                estado=Actividad.Estado.PUBLICADA,
            ),
        )
        impacto.invalidar()
        self.stdout.write(self.style.SUCCESS(f"Actividad #{act.pk} lista: {act.get_absolute_url()} (ONG: {ong})"))
