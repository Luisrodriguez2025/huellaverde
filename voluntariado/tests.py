"""Pruebas automáticas del flujo completo. Ejecutar con:  python manage.py test"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pyotp
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token

from cuentas.models import Organizacion, Rol, Universidad, Usuario

from . import qr_rotativo
from .models import Actividad, Certificado, Inscripcion

CLAVE = "Clave-Segura-2026"


class Base(TestCase):
    def setUp(self):
        self.uni = Universidad.objects.create(nombre="Universidad Demo", siglas="UD", horas_requeridas=500)
        self.ong = Organizacion.objects.create(nombre="ONG Demo", verificada=True)
        self.est = Usuario.objects.create_user("est", password=CLAVE, rol=Rol.VOLUNTARIO, universidad=self.uni,
                                               first_name="Ana", last_name="López", carnet="UD-1")
        self.ong_user = Usuario.objects.create_user("ong", password=CLAVE, rol=Rol.ONG, organizacion=self.ong,
                                                    mfa_secreto=pyotp.random_base32(), mfa_activo=True)
        ahora = timezone.now()
        self.act = Actividad.objects.create(
            organizacion=self.ong, titulo="Limpieza", tipo="playa", descripcion="x",
            inicio=ahora - timedelta(minutes=30), fin=ahora + timedelta(hours=3),
            lugar="Playa", latitud=13.5, longitud=-89.3, radio_metros=300, cupo=2, horas=Decimal(4),
        )

    def entrar_ong(self):
        self.client.post(reverse("cuentas:login"), {"username": "ong", "password": CLAVE})
        codigo = pyotp.TOTP(self.ong_user.mfa_secreto).now()
        return self.client.post(reverse("cuentas:mfa_verificar"), {"codigo": codigo})


class MFATests(Base):
    def test_ong_no_queda_autenticada_sin_codigo(self):
        self.client.post(reverse("cuentas:login"), {"username": "ong", "password": CLAVE})
        r = self.client.get(reverse("voluntariado:panel"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("cuentas:login"), r.url)

    def test_codigo_incorrecto_y_correcto(self):
        self.client.post(reverse("cuentas:login"), {"username": "ong", "password": CLAVE})
        r = self.client.post(reverse("cuentas:mfa_verificar"), {"codigo": "000000"})
        self.assertContains(r, "Código incorrecto")
        r = self.entrar_ong()
        self.assertEqual(self.client.get(reverse("voluntariado:panel")).status_code, 200)

    def test_rol_privilegiado_sin_mfa_es_obligado_a_configurarlo(self):
        Usuario.objects.create_user("coord", password=CLAVE, rol=Rol.COORDINADOR, universidad=self.uni)
        self.client.post(reverse("cuentas:login"), {"username": "coord", "password": CLAVE})
        r = self.client.get(reverse("voluntariado:panel"))
        self.assertRedirects(r, reverse("cuentas:mfa_configurar"))


class QRTests(Base):
    def test_token_cambia_y_caduca(self):
        t0 = 1_800_000_000
        with mock.patch("time.time", return_value=t0):
            token = qr_rotativo.generar_token(self.act)
            self.assertTrue(qr_rotativo.token_valido(self.act, token))
        with mock.patch("time.time", return_value=t0 + 35):  # siguiente ventana: aún se tolera
            self.assertTrue(qr_rotativo.token_valido(self.act, token))
        with mock.patch("time.time", return_value=t0 + 95):  # 3 ventanas después: caducó
            self.assertFalse(qr_rotativo.token_valido(self.act, token))

    def test_token_de_otra_actividad_no_sirve(self):
        otra = Actividad.objects.get(pk=self.act.pk)
        otra.pk = None
        otra.secreto_qr = "otro"
        otra.save()
        self.assertFalse(qr_rotativo.token_valido(otra, qr_rotativo.generar_token(self.act)))


class FlujoCompletoTests(Base):
    def test_inscripcion_asistencia_validacion_certificado(self):
        # 1. El estudiante se inscribe
        self.client.login(username="est", password=CLAVE)
        self.client.post(reverse("voluntariado:inscribir", args=[self.act.pk]))
        ins = Inscripcion.objects.get(actividad=self.act, voluntario=self.est)

        # 2. Escanea el QR al llegar (dentro del radio)
        token = qr_rotativo.generar_token(self.act)
        url = reverse("voluntariado:asistencia", args=[self.act.pk, token])
        r = self.client.post(url, {"token": token, "lat": 13.5005, "lng": -89.3005})
        self.assertTrue(r.json()["ok"])
        self.assertTrue(r.json()["en_rango"])

        # 3. Escanea al salir 3 horas después
        ins.refresh_from_db()
        ins.entrada -= timedelta(hours=3)
        ins.save()
        r = self.client.post(url, {"token": token, "lat": 13.5, "lng": -89.3})
        self.assertEqual(r.json()["tipo"], "salida")
        ins.refresh_from_db()
        self.assertAlmostEqual(ins.horas_sugeridas, 3.0, delta=0.1)

        # 4. La ONG valida y registra impacto
        self.client.logout()
        self.entrar_ong()
        r = self.client.post(
            reverse("voluntariado:validar", args=[self.act.pk]),
            {f"validar_{ins.pk}": "on", f"horas_{ins.pk}": "3", "basura_kg": "45", "reciclable_kg": "10",
             "arboles": "0", "metros_limpios": "200"},
        )
        self.assertEqual(r.status_code, 302)
        ins.refresh_from_db()
        self.assertTrue(ins.validada)
        self.assertEqual(ins.horas_validadas, Decimal("3"))
        cert = Certificado.objects.get(inscripcion=ins)

        # 5. Verificación pública (web y API) y PDF
        self.client.logout()
        self.assertContains(self.client.get(reverse("voluntariado:verificar_codigo", args=[cert.codigo])), "Certificado válido")
        api = self.client.get(reverse("api_certificado", args=[cert.codigo])).json()
        self.assertTrue(api["valido"])
        self.client.login(username="est", password=CLAVE)
        pdf = self.client.get(reverse("voluntariado:certificado_pdf", args=[cert.codigo]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_qr_expirado_rechazado(self):
        Inscripcion.objects.create(actividad=self.act, voluntario=self.est)
        self.client.login(username="est", password=CLAVE)
        r = self.client.post(reverse("voluntariado:asistencia", args=[self.act.pk, "abc"]), {"token": "viejo"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("expiró", r.json()["mensaje"])

    def test_fuera_de_rango_se_registra_con_alerta(self):
        Inscripcion.objects.create(actividad=self.act, voluntario=self.est)
        self.client.login(username="est", password=CLAVE)
        token = qr_rotativo.generar_token(self.act)
        r = self.client.post(reverse("voluntariado:asistencia", args=[self.act.pk, token]),
                             {"token": token, "lat": 13.7, "lng": -89.2})
        self.assertTrue(r.json()["ok"])
        self.assertFalse(r.json()["en_rango"])

    def test_cupo_lleno(self):
        for i in range(2):
            u = Usuario.objects.create_user(f"u{i}", password=CLAVE)
            Inscripcion.objects.create(actividad=self.act, voluntario=u)
        self.client.login(username="est", password=CLAVE)
        self.client.post(reverse("voluntariado:inscribir", args=[self.act.pk]))
        self.assertFalse(Inscripcion.objects.filter(voluntario=self.est).exists())

    def test_ong_no_gestiona_actividades_ajenas(self):
        otra = Organizacion.objects.create(nombre="Otra", verificada=True)
        sec = pyotp.random_base32()
        Usuario.objects.create_user("ong2", password=CLAVE, rol=Rol.ONG, organizacion=otra,
                                    mfa_secreto=sec, mfa_activo=True)
        self.client.post(reverse("cuentas:login"), {"username": "ong2", "password": CLAVE})
        self.client.post(reverse("cuentas:mfa_verificar"), {"codigo": pyotp.TOTP(sec).now()})
        self.assertEqual(self.client.get(reverse("voluntariado:qr_pantalla", args=[self.act.pk])).status_code, 403)


class APITests(Base):
    def test_actividades_e_impacto_publicos(self):
        r = self.client.get("/api/v1/actividades/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 1)
        self.assertIn("max-age=60", r["Cache-Control"])
        self.assertEqual(self.client.get("/api/v1/impacto/").status_code, 200)

    def test_horas_requiere_token_de_coordinador(self):
        self.assertIn(self.client.get("/api/v1/universidad/horas/").status_code, (401, 403))
        coord = Usuario.objects.create_user("coord", password=CLAVE, rol=Rol.COORDINADOR, universidad=self.uni)
        token = Token.objects.create(user=coord)
        r = self.client.get("/api/v1/universidad/horas/", HTTP_AUTHORIZATION=f"Token {token.key}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["estudiantes"][0]["carnet"], "UD-1")

    def test_health_y_encabezado_de_instancia(self):
        r = self.client.get("/health/")
        self.assertEqual(r.content, b"ok")
        self.assertIn("X-Served-By", r)


@override_settings(DEBUG=False)
class PaginasTests(TestCase):
    def test_paginas_publicas_con_datos_demo(self):
        from django.core.management import call_command

        call_command("createcachetable", verbosity=0)
        call_command("datos_demo", verbosity=0)
        for url in ["/", "/actividades/", "/impacto/", "/verificar/",
                    "/cuentas/entrar/", "/cuentas/registro/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class DocumentacionAPISoloAdminTests(Base):
    def test_anonimo_y_estudiante_no_ven_la_documentacion(self):
        r = self.client.get("/api/docs/")
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("cuentas:login"), r.url)
        self.client.login(username="est", password=CLAVE)
        self.assertEqual(self.client.get("/api/docs/").status_code, 302)
        self.assertEqual(self.client.get("/api/schema/").status_code, 302)
        self.assertNotContains(self.client.get("/"), "/api/docs/")

    def test_admin_ve_la_documentacion(self):
        sec = pyotp.random_base32()
        Usuario.objects.create_user("jefe", password=CLAVE, rol=Rol.ADMIN, is_staff=True, is_superuser=True,
                                    mfa_secreto=sec, mfa_activo=True)
        self.client.post(reverse("cuentas:login"), {"username": "jefe", "password": CLAVE})
        self.client.post(reverse("cuentas:mfa_verificar"), {"codigo": pyotp.TOTP(sec).now()})
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        self.assertEqual(self.client.get("/api/schema/").status_code, 200)
        self.assertContains(self.client.get("/"), "/api/docs/")


class CachePorBloquesTests(Base):
    """La segunda visita se arma desde la caché en memoria, sin tocar la BD,
    y un cambio en los datos invalida los bloques al instante."""

    def setUp(self):
        super().setUp()
        from django.core.cache import cache
        cache.clear()

    def test_segunda_visita_sin_consultas_sql(self):
        from django.core.cache import cache
        for nombre in ("voluntariado:inicio", "voluntariado:impacto", "voluntariado:actividades"):
            cache.clear()
            url = reverse(nombre)
            primera = self.client.get(url)
            self.assertGreater(int(primera["X-DB-Queries"]), 0, nombre)
            with self.assertNumQueries(0):
                segunda = self.client.get(url)
            self.assertEqual(segunda["X-DB-Queries"], "0")
            self.assertIn("Server-Timing", segunda)

    def test_cambio_de_datos_invalida_los_bloques(self):
        url = reverse("voluntariado:actividades")
        self.assertContains(self.client.get(url), "Limpieza")
        self.act.titulo = "Reforestación en El Imposible"
        self.act.save()  # la señal sube la versión de la caché
        r = self.client.get(url)
        self.assertContains(r, "Reforestación en El Imposible")
        self.assertGreater(int(r["X-DB-Queries"]), 0)

    def test_la_pagina_completa_no_se_cachea(self):
        # El bloque de actividades está en caché, pero la barra de navegación
        # cambia según quién visita: no se mezclan datos entre usuarios.
        url = reverse("voluntariado:inicio")
        self.client.get(url)
        self.client.post(reverse("cuentas:login"), {"username": "est", "password": CLAVE})
        r = self.client.get(url)
        self.assertContains(r, "Ana")
        self.client.logout()
        self.assertNotContains(self.client.get(url), "Ana")
