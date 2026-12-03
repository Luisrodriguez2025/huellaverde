import pyotp
from django.contrib.auth.models import AbstractUser
from django.db import models


class Rol(models.TextChoices):
    VOLUNTARIO = "voluntario", "Voluntario (estudiante)"
    ONG = "ong", "ONG ambiental"
    COORDINADOR = "coordinador", "Coordinador de proyección social"
    ADMIN = "admin", "Administrador"


# Roles con permisos sensibles: no pueden usar la plataforma sin MFA.
ROLES_CON_MFA_OBLIGATORIO = {Rol.ONG, Rol.COORDINADOR, Rol.ADMIN}


class Universidad(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    siglas = models.CharField(max_length=20)
    horas_requeridas = models.PositiveIntegerField(default=500)
    verificada = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "universidades"
        ordering = ["nombre"]

    def __str__(self):
        return self.siglas


class Organizacion(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    descripcion = models.TextField(blank=True)
    correo = models.EmailField(blank=True)
    sitio_web = models.URLField(blank=True)
    verificada = models.BooleanField(
        default=False, help_text="Solo las ONG verificadas por el administrador pueden publicar actividades."
    )

    class Meta:
        verbose_name = "organización (ONG)"
        verbose_name_plural = "organizaciones (ONG)"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.VOLUNTARIO)
    universidad = models.ForeignKey(Universidad, null=True, blank=True, on_delete=models.SET_NULL)
    organizacion = models.ForeignKey(Organizacion, null=True, blank=True, on_delete=models.SET_NULL)
    carnet = models.CharField("carné estudiantil", max_length=30, blank=True)

    # Autenticación multifactor (TOTP, compatible con Google Authenticator,
    # Microsoft Authenticator, Authy, etc.)
    mfa_secreto = models.CharField(max_length=64, blank=True)
    mfa_activo = models.BooleanField(default=False)

    @property
    def requiere_mfa(self):
        return self.rol in ROLES_CON_MFA_OBLIGATORIO or self.is_superuser

    def totp(self):
        if not self.mfa_secreto:
            self.mfa_secreto = pyotp.random_base32()
        return pyotp.TOTP(self.mfa_secreto)

    def verificar_codigo_mfa(self, codigo):
        if not self.mfa_secreto:
            return False
        codigo = (codigo or "").replace(" ", "")
        # valid_window=1 tolera ±30 s de diferencia entre el reloj del
        # teléfono y el del servidor.
        return pyotp.TOTP(self.mfa_secreto).verify(codigo, valid_window=1)

    @property
    def horas_validadas(self):
        from voluntariado.models import Inscripcion

        total = Inscripcion.objects.filter(voluntario=self, validada=True).aggregate(
            t=models.Sum("horas_validadas")
        )["t"]
        return total or 0
