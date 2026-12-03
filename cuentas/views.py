"""Inicio de sesión en dos pasos: contraseña + código TOTP (MFA)."""
import io

import qrcode
import qrcode.image.svg
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CodigoMFAForm, RegistroVoluntarioForm
from .models import Usuario

MAX_INTENTOS_MFA = 5


def _destino_seguro(request, por_defecto="voluntariado:panel"):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return por_defecto


def qr_svg(texto):
    img = qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode()


def iniciar_sesion(request):
    """Paso 1: usuario y contraseña. Si tiene MFA, NO se inicia la sesión
    todavía: solo se recuerda quién es y se pide el código."""
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        if user.mfa_activo:
            request.session["mfa_usuario_id"] = user.pk
            request.session["mfa_intentos"] = 0
            request.session["mfa_next"] = _destino_seguro(request)
            return redirect("cuentas:mfa_verificar")
        login(request, user)
        if user.requiere_mfa:
            messages.info(request, "Tu rol requiere autenticación multifactor. Configúrala para continuar.")
            return redirect("cuentas:mfa_configurar")
        return redirect(_destino_seguro(request))
    return render(request, "cuentas/login.html", {"form": form, "next": request.GET.get("next", "")})


def mfa_verificar(request):
    """Paso 2: el código de 6 dígitos de la app autenticadora."""
    uid = request.session.get("mfa_usuario_id")
    if not uid:
        return redirect("cuentas:login")
    user = Usuario.objects.get(pk=uid)
    form = CodigoMFAForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if user.verificar_codigo_mfa(form.cleaned_data["codigo"]):
            destino = request.session.pop("mfa_next", None) or "voluntariado:panel"
            request.session.pop("mfa_usuario_id", None)
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            return redirect(destino)
        intentos = request.session.get("mfa_intentos", 0) + 1
        request.session["mfa_intentos"] = intentos
        if intentos >= MAX_INTENTOS_MFA:
            request.session.flush()
            messages.error(request, "Demasiados intentos fallidos. Inicia sesión de nuevo.")
            return redirect("cuentas:login")
        form.add_error("codigo", f"Código incorrecto. Te quedan {MAX_INTENTOS_MFA - intentos} intentos.")
    return render(request, "cuentas/mfa_verificar.html", {"form": form, "usuario": user})


@login_required
def mfa_configurar(request):
    """Muestra el QR para registrar la cuenta en la app autenticadora y
    activa MFA cuando el usuario demuestra que puede generar códigos."""
    user = request.user
    if user.mfa_activo:
        return render(request, "cuentas/mfa_estado.html")
    totp = user.totp()
    user.save(update_fields=["mfa_secreto"])
    uri = totp.provisioning_uri(name=user.email or user.username, issuer_name=settings.MFA_EMISOR)
    form = CodigoMFAForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if user.verificar_codigo_mfa(form.cleaned_data["codigo"]):
            user.mfa_activo = True
            user.save(update_fields=["mfa_activo"])
            messages.success(request, "Autenticación multifactor activada.")
            return redirect("voluntariado:panel")
        form.add_error("codigo", "El código no coincide. Revisa la hora de tu teléfono e inténtalo de nuevo.")
    return render(
        request,
        "cuentas/mfa_configurar.html",
        {"form": form, "qr": qr_svg(uri), "secreto": user.mfa_secreto},
    )


@login_required
@require_POST
def mfa_desactivar(request):
    user = request.user
    if user.requiere_mfa:
        messages.error(request, "Tu rol no permite desactivar MFA.")
    elif user.verificar_codigo_mfa(request.POST.get("codigo")):
        user.mfa_activo = False
        user.mfa_secreto = ""
        user.save(update_fields=["mfa_activo", "mfa_secreto"])
        messages.success(request, "MFA desactivado.")
    else:
        messages.error(request, "Código incorrecto.")
    return redirect("cuentas:mfa_configurar")


def registro(request):
    form = RegistroVoluntarioForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        user = authenticate(request, username=user.username, password=form.cleaned_data["password1"])
        login(request, user)
        messages.success(request, "¡Bienvenido! Ya puedes inscribirte en actividades.")
        return redirect("voluntariado:actividades")
    return render(request, "cuentas/registro.html", {"form": form})


@require_POST
def salir(request):
    logout(request)
    return redirect("voluntariado:inicio")
