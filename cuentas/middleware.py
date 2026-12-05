from django.shortcuts import redirect
from django.urls import reverse


class MFAObligatorioMiddleware:
    """Obliga a ONG, coordinadores y administradores a activar MFA.

    Si uno de esos usuarios inició sesión pero todavía no configuró su
    aplicación autenticadora, cualquier página lo devuelve a la pantalla de
    configuración de MFA.
    """

    RUTAS_LIBRES = ("/cuentas/mfa/", "/cuentas/salir/", "/static/", "/health/", "/verificar/", "/api/v1/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user is not None
            and user.is_authenticated
            and user.requiere_mfa
            and not user.mfa_activo
            and not request.path.startswith(self.RUTAS_LIBRES)
        ):
            return redirect(reverse("cuentas:mfa_configurar"))
        return self.get_response(request)
