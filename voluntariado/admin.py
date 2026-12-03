from django.contrib import admin

from .models import Actividad, Certificado, Inscripcion, ResultadoImpacto


class InscripcionInline(admin.TabularInline):
    model = Inscripcion
    extra = 0
    fields = ("voluntario", "entrada", "salida", "validada", "horas_validadas")
    readonly_fields = ("entrada", "salida")


@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ("titulo", "organizacion", "tipo", "inicio", "cupo", "horas", "estado")
    list_filter = ("estado", "tipo", "organizacion")
    search_fields = ("titulo", "lugar")
    inlines = [InscripcionInline]


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ("voluntario", "actividad", "entrada", "salida", "validada", "horas_validadas")
    list_filter = ("validada", "actividad__organizacion")


@admin.register(ResultadoImpacto)
class ResultadoAdmin(admin.ModelAdmin):
    list_display = ("actividad", "basura_kg", "reciclable_kg", "arboles", "metros_limpios")


@admin.register(Certificado)
class CertificadoAdmin(admin.ModelAdmin):
    list_display = ("codigo", "inscripcion", "emitido")
    search_fields = ("codigo",)
