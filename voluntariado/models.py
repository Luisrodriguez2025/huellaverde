import math
import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Organizacion


class TipoActividad(models.TextChoices):
    PLAYA = "playa", "Limpieza de playa"
    REFORESTACION = "reforestacion", "Reforestación"
    RECICLAJE = "reciclaje", "Reciclaje y acopio"
    RIO = "rio", "Limpieza de río o lago"
    EDUCACION = "educacion", "Educación ambiental"


# ODS al que aporta cada tipo de actividad (se muestra en la ficha y en el
# panel de impacto).
ODS_POR_TIPO = {
    TipoActividad.PLAYA: "ODS 14 · Vida submarina",
    TipoActividad.REFORESTACION: "ODS 15 · Ecosistemas terrestres",
    TipoActividad.RECICLAJE: "ODS 13 · Acción por el clima",
    TipoActividad.RIO: "ODS 14 · Vida submarina",
    TipoActividad.EDUCACION: "ODS 4.7 · Educación para el desarrollo sostenible",
}


def distancia_metros(lat1, lon1, lat2, lon2):
    """Fórmula de Haversine: distancia sobre la superficie de la Tierra."""
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _secreto_qr():
    return secrets.token_hex(32)


class Actividad(models.Model):
    class Estado(models.TextChoices):
        PUBLICADA = "publicada", "Publicada"
        CERRADA = "cerrada", "Cerrada (horas validadas)"
        CANCELADA = "cancelada", "Cancelada"

    organizacion = models.ForeignKey(Organizacion, on_delete=models.CASCADE, related_name="actividades")
    titulo = models.CharField(max_length=150)
    tipo = models.CharField(max_length=20, choices=TipoActividad.choices)
    descripcion = models.TextField()
    inicio = models.DateTimeField()
    fin = models.DateTimeField()
    lugar = models.CharField(max_length=200)
    departamento = models.CharField(max_length=60, blank=True)
    latitud = models.FloatField()
    longitud = models.FloatField()
    radio_metros = models.PositiveIntegerField(
        default=300, help_text="Distancia máxima desde el punto para considerar válida la asistencia."
    )
    cupo = models.PositiveIntegerField(default=30)
    horas = models.DecimalField("horas sociales que otorga", max_digits=4, decimal_places=1)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PUBLICADA)
    secreto_qr = models.CharField(max_length=64, default=_secreto_qr, editable=False)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["inicio"]
        verbose_name_plural = "actividades"

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("voluntariado:actividad", args=[self.pk])

    @property
    def ods(self):
        return ODS_POR_TIPO.get(self.tipo, "")

    @property
    def inscritos(self):
        return self.inscripciones.filter(cancelada=False).count()

    @property
    def cupos_libres(self):
        return max(self.cupo - self.inscritos, 0)

    @property
    def es_futura(self):
        return self.fin >= timezone.now()

    def en_horario_de_asistencia(self, momento=None):
        """Se acepta el QR desde 1 h antes del inicio hasta 2 h después del fin."""
        momento = momento or timezone.now()
        return self.inicio - timezone.timedelta(hours=1) <= momento <= self.fin + timezone.timedelta(hours=2)


class Inscripcion(models.Model):
    actividad = models.ForeignKey(Actividad, on_delete=models.CASCADE, related_name="inscripciones")
    voluntario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inscripciones")
    creada = models.DateTimeField(auto_now_add=True)
    cancelada = models.BooleanField(default=False)

    # Asistencia registrada con el QR rotativo
    entrada = models.DateTimeField(null=True, blank=True)
    entrada_lat = models.FloatField(null=True, blank=True)
    entrada_lng = models.FloatField(null=True, blank=True)
    entrada_distancia_m = models.FloatField(null=True, blank=True)
    salida = models.DateTimeField(null=True, blank=True)
    salida_lat = models.FloatField(null=True, blank=True)
    salida_lng = models.FloatField(null=True, blank=True)
    salida_distancia_m = models.FloatField(null=True, blank=True)

    # Validación final de la ONG
    validada = models.BooleanField(default=False)
    horas_validadas = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    validada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    validada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("actividad", "voluntario")
        verbose_name_plural = "inscripciones"

    def __str__(self):
        return f"{self.voluntario} → {self.actividad}"

    def _en_rango(self, distancia):
        return distancia is not None and distancia <= self.actividad.radio_metros

    @property
    def entrada_en_rango(self):
        return self._en_rango(self.entrada_distancia_m)

    @property
    def salida_en_rango(self):
        return self._en_rango(self.salida_distancia_m)

    @property
    def horas_sugeridas(self):
        """Horas reales entre entrada y salida, con tope en las que otorga la actividad."""
        if not (self.entrada and self.salida):
            return 0
        reales = (self.salida - self.entrada).total_seconds() / 3600
        return round(min(reales, float(self.actividad.horas)), 1)


class ResultadoImpacto(models.Model):
    actividad = models.OneToOneField(Actividad, on_delete=models.CASCADE, related_name="resultado")
    basura_kg = models.DecimalField("basura recolectada (kg)", max_digits=8, decimal_places=1, default=0)
    reciclable_kg = models.DecimalField("material reciclable (kg)", max_digits=8, decimal_places=1, default=0)
    arboles = models.PositiveIntegerField("árboles plantados", default=0)
    metros_limpios = models.PositiveIntegerField("metros de costa o ribera limpios", default=0)
    notas = models.TextField(blank=True)
    registrado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "resultado de impacto"
        verbose_name_plural = "resultados de impacto"


def _codigo_certificado():
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I para evitar confusiones
    bloque = lambda: "".join(secrets.choice(alfabeto) for _ in range(4))  # noqa: E731
    return f"HV-{bloque()}-{bloque()}"


class Certificado(models.Model):
    inscripcion = models.OneToOneField(Inscripcion, on_delete=models.PROTECT, related_name="certificado")
    codigo = models.CharField(max_length=20, unique=True, default=_codigo_certificado, editable=False)
    emitido = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.codigo

    def get_absolute_url(self):
        return reverse("voluntariado:verificar_codigo", args=[self.codigo])
