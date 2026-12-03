from django.urls import path

from . import views

app_name = "voluntariado"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("actividades/", views.actividades, name="actividades"),
    path("actividades/nueva/", views.actividad_form, name="actividad_nueva"),
    path("actividades/<int:pk>/", views.actividad, name="actividad"),
    path("actividades/<int:pk>/editar/", views.actividad_form, name="actividad_editar"),
    path("actividades/<int:pk>/inscribir/", views.inscribir, name="inscribir"),
    path("actividades/<int:pk>/cancelar/", views.cancelar, name="cancelar"),
    path("actividades/<int:pk>/qr/", views.qr_pantalla, name="qr_pantalla"),
    path("actividades/<int:pk>/qr/actual/", views.qr_actual, name="qr_actual"),
    path("actividades/<int:pk>/validar/", views.validar, name="validar"),
    path("asistencia/<int:pk>/<str:token>/", views.asistencia, name="asistencia"),
    path("panel/", views.panel, name="panel"),
    path("panel/horas.csv", views.exportar_horas_csv, name="exportar_horas"),
    path("impacto/", views.pagina_impacto, name="impacto"),
    path("verificar/", views.verificar, name="verificar"),
    path("verificar/<str:codigo>/", views.verificar_codigo, name="verificar_codigo"),
    path("certificados/<str:codigo>.pdf", views.certificado_pdf, name="certificado_pdf"),
]
