from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from voluntariado import api, views

# El panel de administración usa el mismo inicio de sesión con MFA que el sitio.
admin.site.login = login_required(admin.site.login)
admin.site.site_header = "Huella Verde SV · Administración"

def solo_admin(vista):
    """Exige sesión de un administrador (is_staff); si no, manda al inicio de sesión."""
    return staff_member_required(vista, login_url="cuentas:login")


api_v1 = [
    path("actividades/", api.ActividadesAPI.as_view(), name="api_actividades"),
    path("actividades/<int:pk>/", api.ActividadAPI.as_view(), name="api_actividad"),
    path("certificados/<str:codigo>/", api.certificado_api, name="api_certificado"),
    path("impacto/", api.impacto_api, name="api_impacto"),
    path("universidad/horas/", api.horas_universidad_api, name="api_horas_universidad"),
]

urlpatterns = [
    path("health/", views.health, name="health"),
    path("admin/", admin.site.urls),
    path("cuentas/", include("cuentas.urls")),
    path("api/v1/", include(api_v1)),
    # La documentación de la API (Swagger) solo la ven los administradores.
    path("api/schema/", solo_admin(SpectacularAPIView.as_view()), name="api_schema"),
    path("api/docs/", solo_admin(SpectacularSwaggerView.as_view(url_name="api_schema")), name="api_docs"),
    path("", include("voluntariado.urls")),
]
