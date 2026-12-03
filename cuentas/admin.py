from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Organizacion, Universidad, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "get_full_name", "rol", "universidad", "organizacion", "mfa_activo")
    list_filter = ("rol", "mfa_activo", "universidad", "organizacion")
    fieldsets = UserAdmin.fieldsets + (
        ("Huella Verde", {"fields": ("rol", "universidad", "organizacion", "carnet", "mfa_activo")}),
    )


@admin.register(Organizacion)
class OrganizacionAdmin(admin.ModelAdmin):
    list_display = ("nombre", "correo", "verificada")
    list_editable = ("verificada",)


@admin.register(Universidad)
class UniversidadAdmin(admin.ModelAdmin):
    list_display = ("nombre", "siglas", "horas_requeridas", "verificada")
    list_editable = ("verificada",)
