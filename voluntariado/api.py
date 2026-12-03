"""API REST pública (v1).

Endpoints:
  GET /api/v1/actividades/               actividades abiertas (filtro ?tipo=)
  GET /api/v1/actividades/{id}/          detalle de una actividad
  GET /api/v1/certificados/{codigo}/     verificar un certificado
  GET /api/v1/impacto/                   indicadores de impacto ambiental
  GET /api/v1/universidad/horas/         horas de los estudiantes (token de coordinador)

Documentación interactiva (Swagger) en /api/docs/.
"""
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_control
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import generics, permissions, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from cuentas.models import Rol

from . import impacto
from .models import Actividad, Certificado
from .views import _horas_por_estudiante


class ActividadSerializer(serializers.ModelSerializer):
    organizacion = serializers.CharField(source="organizacion.nombre")
    tipo_nombre = serializers.CharField(source="get_tipo_display")
    ods = serializers.CharField()
    cupos_libres = serializers.IntegerField()
    url = serializers.SerializerMethodField()

    class Meta:
        model = Actividad
        fields = [
            "id", "titulo", "tipo", "tipo_nombre", "ods", "organizacion", "descripcion", "inicio", "fin",
            "lugar", "departamento", "latitud", "longitud", "cupo", "cupos_libres", "horas", "url",
        ]

    def get_url(self, obj) -> str:
        return self.context["request"].build_absolute_uri(obj.get_absolute_url())


@method_decorator(cache_control(public=True, max_age=60), name="dispatch")
class ActividadesAPI(generics.ListAPIView):
    serializer_class = ActividadSerializer

    def get_queryset(self):
        qs = Actividad.objects.filter(estado=Actividad.Estado.PUBLICADA, fin__gte=timezone.now()).select_related(
            "organizacion"
        )
        tipo = self.request.query_params.get("tipo")
        return qs.filter(tipo=tipo) if tipo else qs


class ActividadAPI(generics.RetrieveAPIView):
    serializer_class = ActividadSerializer
    queryset = Actividad.objects.select_related("organizacion")


class CertificadoSerializer(serializers.Serializer):
    valido = serializers.BooleanField()
    codigo = serializers.CharField()
    voluntario = serializers.CharField(required=False)
    universidad = serializers.CharField(required=False, allow_null=True)
    actividad = serializers.CharField(required=False)
    organizacion = serializers.CharField(required=False)
    fecha = serializers.DateTimeField(required=False)
    horas = serializers.DecimalField(max_digits=4, decimal_places=1, required=False)


@extend_schema(responses=CertificadoSerializer)
@api_view(["GET"])
def certificado_api(request, codigo):
    cert = (
        Certificado.objects.select_related(
            "inscripcion__voluntario__universidad", "inscripcion__actividad__organizacion"
        )
        .filter(codigo=codigo.upper())
        .first()
    )
    if not cert:
        return Response({"valido": False, "codigo": codigo.upper()}, status=404)
    ins = cert.inscripcion
    return Response(
        {
            "valido": True,
            "codigo": cert.codigo,
            "voluntario": ins.voluntario.get_full_name(),
            "universidad": ins.voluntario.universidad.nombre if ins.voluntario.universidad else None,
            "actividad": ins.actividad.titulo,
            "organizacion": ins.actividad.organizacion.nombre,
            "fecha": ins.actividad.inicio,
            "horas": ins.horas_validadas,
        }
    )


@extend_schema(
    responses=inline_serializer(
        "Impacto",
        {
            "voluntarios": serializers.IntegerField(),
            "horas_validadas": serializers.FloatField(),
            "basura_kg": serializers.FloatField(),
            "arboles": serializers.IntegerField(),
            "metros_limpios": serializers.IntegerField(),
        },
    )
)
@api_view(["GET"])
def impacto_api(request):
    resp = Response(impacto.resumen())
    resp["Cache-Control"] = "public, max-age=60"
    return resp


class EsCoordinador(permissions.BasePermission):
    message = "Se requiere un token de coordinador de universidad."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.rol == Rol.COORDINADOR)


@extend_schema(
    responses=inline_serializer(
        "HorasUniversidad",
        {
            "universidad": serializers.CharField(),
            "estudiantes": inline_serializer(
                "HorasEstudiante",
                {
                    "carnet": serializers.CharField(),
                    "nombre": serializers.CharField(),
                    "correo": serializers.EmailField(),
                    "actividades_validadas": serializers.IntegerField(),
                    "horas_validadas": serializers.FloatField(),
                    "horas_requeridas": serializers.IntegerField(),
                },
                many=True,
            ),
        },
    ),
    description="Horas sociales validadas de los estudiantes de la universidad del coordinador. "
    "Autenticación: encabezado `Authorization: Token <token>`."
)
@api_view(["GET"])
@permission_classes([EsCoordinador])
def horas_universidad_api(request):
    uni = request.user.universidad
    datos = [
        {
            "carnet": e.carnet,
            "nombre": e.get_full_name(),
            "correo": e.email,
            "actividades_validadas": e.actividades,
            "horas_validadas": float(e.horas or 0),
            "horas_requeridas": uni.horas_requeridas,
        }
        for e in _horas_por_estudiante(uni)
    ]
    return Response({"universidad": uni.nombre, "estudiantes": datos})
