from django.urls import path

from . import views

app_name = "cuentas"

urlpatterns = [
    path("entrar/", views.iniciar_sesion, name="login"),
    path("salir/", views.salir, name="salir"),
    path("registro/", views.registro, name="registro"),
    path("mfa/verificar/", views.mfa_verificar, name="mfa_verificar"),
    path("mfa/configurar/", views.mfa_configurar, name="mfa_configurar"),
    path("mfa/desactivar/", views.mfa_desactivar, name="mfa_desactivar"),
]
