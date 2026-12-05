import csv
from decimal import Decimal, InvalidOperation
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import cache_control, never_cache
from django.utils.functional import SimpleLazyObject
from django.views.decorators.http import require_POST

from cuentas.models import Rol, Usuario
from cuentas.views import qr_svg

from . import cache_bloques, impacto, qr_rotativo
from .certificados import generar_pdf
from .forms import ActividadForm, ResultadoForm
from .models import Actividad, Certificado, Inscripcion, ResultadoImpacto, TipoActividad, distancia_metros


def rol_requerido(*roles):
    def deco(vista):
        @wraps(vista)
        @login_required
        def envuelta(request, *args, **kwargs):
            if request.user.rol not in roles and not request.user.is_superuser:
                raise PermissionDenied("Tu rol no tiene acceso a esta sección.")
            return vista(request, *args, **kwargs)

        return envuelta

    return deco


def _actividad_de_mi_ong(request, pk):
    act = get_object_or_404(Actividad, pk=pk)
    if not request.user.is_superuser and act.organizacion_id != request.user.organizacion_id:
        raise PermissionDenied("Esta actividad pertenece a otra organización.")
    return act


def health(request):
    """Revisión de salud para el balanceador: responde rápido y sin tocar la
    base de datos, para que una falla de la BD no saque a todas las instancias."""
    return HttpResponse("ok", content_type="text/plain")


# ---------------------------------------------------------------- públicas
def inicio(request):
    proximas = (
        Actividad.objects.filter(estado=Actividad.Estado.PUBLICADA, fin__gte=timezone.now())
        .select_related("organizacion")[:4]
    )
    # Se pasan consultas "perezosas" (queryset y objeto diferido): solo se
    # ejecutan si el bloque no está en caché, y como máximo una vez por petición.
    # Con la caché caliente, la página no toca la base de datos.
    return render(
        request,
        "voluntariado/inicio.html",
        {
            "proximas": proximas,
            "impacto": SimpleLazyObject(impacto.resumen),
            "qr_muestra": lambda: qr_svg(settings.SITE_URL + reverse("voluntariado:verificar")),
        },
    )


def actividades(request):
    tipo = request.GET.get("tipo") or ""
    if tipo not in TipoActividad.values:
        tipo = ""
    qs = Actividad.objects.filter(estado=Actividad.Estado.PUBLICADA, fin__gte=timezone.now()).select_related(
        "organizacion"
    ).annotate(n_inscritos=Count("inscripciones", filter=Q(inscripciones__cancelada=False)))
    if tipo:
        qs = qs.filter(tipo=tipo)

    def calcular_puntos():
        return [
            {
                "id": a.pk, "titulo": a.titulo, "lat": a.latitud, "lng": a.longitud,
                "tipo": a.get_tipo_display(), "clave": a.tipo, "url": a.get_absolute_url(),
                "fecha": timezone.localtime(a.inicio).strftime("%d/%m/%Y %H:%M"),
            }
            for a in qs
        ]

    # Caché de resultado de consulta: los puntos del mapa se guardan en memoria
    # por tipo de actividad; la lista de tarjetas se guarda como bloque HTML.
    puntos = cache_bloques.obtener("mapa", calcular_puntos, tipo or "todos")
    return render(
        request,
        "voluntariado/actividades.html",
        {"actividades": qs, "puntos": puntos, "tipos": TipoActividad.choices, "tipo": tipo},
    )


def actividad(request, pk):
    act = get_object_or_404(Actividad.objects.select_related("organizacion"), pk=pk)
    mi_inscripcion = None
    if request.user.is_authenticated:
        mi_inscripcion = act.inscripciones.filter(voluntario=request.user).first()
    es_mi_ong = request.user.is_authenticated and (
        request.user.is_superuser or request.user.organizacion_id == act.organizacion_id
    )
    return render(
        request,
        "voluntariado/actividad.html",
        {"act": act, "mi_inscripcion": mi_inscripcion, "es_mi_ong": es_mi_ong},
    )


@cache_control(public=True, max_age=60)
def pagina_impacto(request):
    # cache_control(public, max_age=60) permite que CloudFront guarde esta
    # página 60 s en el borde: miles de visitas, una sola consulta a la BD.
    return render(request, "voluntariado/impacto.html", {"impacto": SimpleLazyObject(impacto.resumen)})


def verificar(request):
    codigo = (request.GET.get("codigo") or "").strip().upper()
    if codigo:
        return redirect("voluntariado:verificar_codigo", codigo=codigo)
    return render(request, "voluntariado/verificar.html")


def verificar_codigo(request, codigo):
    cert = (
        Certificado.objects.select_related(
            "inscripcion__voluntario__universidad", "inscripcion__actividad__organizacion"
        )
        .filter(codigo=codigo.upper())
        .first()
    )
    return render(request, "voluntariado/verificar.html", {"cert": cert, "codigo": codigo})


# ------------------------------------------------------------ voluntario
@rol_requerido(Rol.VOLUNTARIO)
@require_POST
def inscribir(request, pk):
    with transaction.atomic():
        # select_for_update bloquea la fila: dos estudiantes no pueden tomar
        # el último cupo al mismo tiempo aunque lleguen a instancias distintas.
        act = Actividad.objects.select_for_update().get(pk=pk)
        if act.estado != Actividad.Estado.PUBLICADA or not act.es_futura:
            messages.error(request, "Esta actividad ya no recibe inscripciones.")
        elif act.cupos_libres <= 0:
            messages.error(request, "La actividad ya no tiene cupos.")
        else:
            ins, creada = Inscripcion.objects.get_or_create(actividad=act, voluntario=request.user)
            if not creada and ins.cancelada:
                ins.cancelada = False
                ins.save(update_fields=["cancelada"])
            messages.success(request, "¡Inscripción confirmada! Te esperamos.")
    return redirect(act)


@rol_requerido(Rol.VOLUNTARIO)
@require_POST
def cancelar(request, pk):
    ins = get_object_or_404(Inscripcion, actividad_id=pk, voluntario=request.user)
    if ins.entrada:
        messages.error(request, "Ya registraste asistencia; no puedes cancelar.")
    else:
        ins.cancelada = True
        ins.save(update_fields=["cancelada"])
        messages.info(request, "Inscripción cancelada.")
    return redirect(ins.actividad)


@never_cache
@rol_requerido(Rol.VOLUNTARIO)
def asistencia(request, pk, token):
    """Página que abre el estudiante al escanear el QR. Pide la ubicación del
    teléfono y la envía junto con el token."""
    act = get_object_or_404(Actividad, pk=pk)
    ins = act.inscripciones.filter(voluntario=request.user, cancelada=False).first()

    if request.method == "GET":
        return render(request, "voluntariado/asistencia.html", {"act": act, "ins": ins, "token": token})

    def responder(ok, mensaje, **extra):
        return JsonResponse({"ok": ok, "mensaje": mensaje, **extra}, status=200 if ok else 400)

    if not ins:
        return responder(False, "No estás inscrito en esta actividad.")
    if not act.en_horario_de_asistencia():
        return responder(False, "La actividad no está en horario de registro.")
    if not qr_rotativo.token_valido(act, request.POST.get("token")):
        return responder(False, "El código QR expiró. Escanea el código que se muestra ahora.")
    try:
        lat, lng = float(request.POST["lat"]), float(request.POST["lng"])
        distancia = distancia_metros(lat, lng, act.latitud, act.longitud)
    except (KeyError, ValueError):
        lat = lng = distancia = None

    ahora = timezone.now()
    if not ins.entrada:
        ins.entrada, ins.entrada_lat, ins.entrada_lng, ins.entrada_distancia_m = ahora, lat, lng, distancia
        tipo = "entrada"
    elif not ins.salida:
        if (ahora - ins.entrada).total_seconds() < 600:
            return responder(False, "Tu entrada ya está registrada. Escanea de nuevo al salir.")
        ins.salida, ins.salida_lat, ins.salida_lng, ins.salida_distancia_m = ahora, lat, lng, distancia
        tipo = "salida"
    else:
        return responder(False, "Ya registraste tu entrada y tu salida.")
    ins.save()

    en_rango = distancia is not None and distancia <= act.radio_metros
    aviso = (
        "" if en_rango else
        " Atención: tu ubicación no está dentro del área de la actividad; la ONG lo revisará."
    )
    hora = timezone.localtime(ahora).strftime("%H:%M")
    return responder(True, f"{tipo.capitalize()} registrada a las {hora}.{aviso}", tipo=tipo, en_rango=en_rango)


@login_required
def certificado_pdf(request, codigo):
    cert = get_object_or_404(Certificado.objects.select_related("inscripcion__actividad"), codigo=codigo)
    ins = cert.inscripcion
    u = request.user
    puede = (
        u.is_superuser
        or ins.voluntario_id == u.pk
        or (u.rol == Rol.ONG and u.organizacion_id == ins.actividad.organizacion_id)
        or (u.rol == Rol.COORDINADOR and u.universidad_id and u.universidad_id == ins.voluntario.universidad_id)
    )
    if not puede:
        raise PermissionDenied
    resp = HttpResponse(generar_pdf(cert), content_type="application/pdf")
    resp["Content-Disposition"] = f'inline; filename="certificado-{cert.codigo}.pdf"'
    return resp


# --------------------------------------------------------------- panel
@login_required
def panel(request):
    u = request.user
    if u.rol == Rol.ONG:
        acts = (
            Actividad.objects.filter(organizacion=u.organizacion)
            .annotate(n_inscritos=Count("inscripciones", filter=Q(inscripciones__cancelada=False)))
            .order_by("-inicio")
        )
        return render(request, "voluntariado/panel_ong.html", {"actividades": acts})
    if u.rol == Rol.COORDINADOR:
        return panel_coordinador(request)
    if u.rol == Rol.ADMIN or u.is_superuser:
        return render(request, "voluntariado/panel_admin.html", {"impacto": impacto.resumen(usar_cache=False)})

    inscripciones = (
        u.inscripciones.filter(cancelada=False)
        .select_related("actividad__organizacion", "certificado")
        .order_by("-actividad__inicio")
    )
    horas = u.horas_validadas
    requeridas = u.universidad.horas_requeridas if u.universidad else 500
    return render(
        request,
        "voluntariado/panel_voluntario.html",
        {
            "inscripciones": inscripciones,
            "horas": horas,
            "requeridas": requeridas,
            "avance": min(int(float(horas) / requeridas * 100), 100) if requeridas else 0,
        },
    )


def _horas_por_estudiante(universidad):
    return (
        Usuario.objects.filter(universidad=universidad, rol=Rol.VOLUNTARIO)
        .annotate(
            horas=Sum("inscripciones__horas_validadas", filter=Q(inscripciones__validada=True)),
            actividades=Count("inscripciones", filter=Q(inscripciones__validada=True)),
        )
        .order_by("last_name", "first_name")
    )


@rol_requerido(Rol.COORDINADOR)
def panel_coordinador(request):
    from rest_framework.authtoken.models import Token

    token, _ = Token.objects.get_or_create(user=request.user)
    return render(
        request,
        "voluntariado/panel_coordinador.html",
        {"estudiantes": _horas_por_estudiante(request.user.universidad), "token": token.key},
    )


@rol_requerido(Rol.COORDINADOR)
def exportar_horas_csv(request):
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="horas-sociales.csv"'
    resp.write("﻿")  # BOM para que Excel respete las tildes
    w = csv.writer(resp)
    w.writerow(["Carné", "Apellidos", "Nombres", "Correo", "Actividades validadas", "Horas validadas"])
    for e in _horas_por_estudiante(request.user.universidad):
        w.writerow([e.carnet, e.last_name, e.first_name, e.email, e.actividades, e.horas or 0])
    return resp


# ------------------------------------------------------------------ ONG
@rol_requerido(Rol.ONG)
def actividad_form(request, pk=None):
    if not request.user.is_superuser and not (request.user.organizacion and request.user.organizacion.verificada):
        messages.error(request, "Tu organización debe estar verificada para publicar actividades.")
        return redirect("voluntariado:panel")
    act = _actividad_de_mi_ong(request, pk) if pk else None
    form = ActividadForm(request.POST or None, instance=act)
    if request.method == "POST" and form.is_valid():
        nueva = form.save(commit=False)
        if not act:
            nueva.organizacion = request.user.organizacion
        nueva.save()
        impacto.invalidar()
        messages.success(request, "Actividad guardada y publicada.")
        return redirect(nueva)
    return render(request, "voluntariado/actividad_form.html", {"form": form, "act": act})


@never_cache
@rol_requerido(Rol.ONG)
def qr_pantalla(request, pk):
    act = _actividad_de_mi_ong(request, pk)
    return render(request, "voluntariado/qr_pantalla.html", {"act": act})


@never_cache
@rol_requerido(Rol.ONG)
def qr_actual(request, pk):
    """JSON con el QR vigente; la pantalla de la ONG lo pide cada pocos segundos."""
    act = _actividad_de_mi_ong(request, pk)
    token = qr_rotativo.generar_token(act)
    url = settings.SITE_URL + reverse("voluntariado:asistencia", args=[act.pk, token])
    registrados = act.inscripciones.filter(entrada__isnull=False).count()
    return JsonResponse(
        {"svg": qr_svg(url), "url": url, "expira_en": qr_rotativo.segundos_restantes(), "registrados": registrados}
    )


@rol_requerido(Rol.ONG)
def validar(request, pk):
    act = _actividad_de_mi_ong(request, pk)
    resultado = ResultadoImpacto.objects.filter(actividad=act).first()
    form = ResultadoForm(request.POST or None, instance=resultado)
    inscripciones = act.inscripciones.filter(cancelada=False).select_related("voluntario__universidad")

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            res = form.save(commit=False)
            res.actividad = act
            res.save()
            emitidos = 0
            for ins in inscripciones:
                if request.POST.get(f"validar_{ins.pk}"):
                    try:
                        horas = Decimal(request.POST.get(f"horas_{ins.pk}") or ins.horas_sugeridas)
                    except InvalidOperation:
                        horas = Decimal(str(ins.horas_sugeridas))
                    ins.horas_validadas = min(max(horas, Decimal(0)), act.horas)
                    ins.validada = ins.horas_validadas > 0
                    ins.validada_por, ins.validada_en = request.user, timezone.now()
                    ins.save()
                    if ins.validada:
                        Certificado.objects.get_or_create(inscripcion=ins)
                        emitidos += 1
                elif not hasattr(ins, "certificado"):
                    ins.validada, ins.horas_validadas = False, 0
                    ins.save(update_fields=["validada", "horas_validadas"])
            act.estado = Actividad.Estado.CERRADA
            act.save(update_fields=["estado"])
        impacto.invalidar()
        messages.success(request, f"Actividad cerrada. Se emitieron {emitidos} certificados.")
        return redirect("voluntariado:panel")

    return render(
        request, "voluntariado/validar.html", {"act": act, "inscripciones": inscripciones, "form": form}
    )
