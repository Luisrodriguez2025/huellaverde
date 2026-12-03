"""Datos de demostración: universidades, ONG, usuarios, actividades e impacto.

Las ONG y los estudiantes son ficticios (marcados como demo). Contraseña de
todos los usuarios demo: variable DEMO_PASSWORD o "HuellaVerde2026!".
"""
import os
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from cuentas.models import Organizacion, Rol, Universidad, Usuario
from voluntariado import impacto
from voluntariado.models import Actividad, Certificado, Inscripcion, ResultadoImpacto, TipoActividad

UNIVERSIDADES = [
    ("Universidad Dr. José Matías Delgado", "UJMD", 500),
    ("Universidad de El Salvador", "UES", 500),
    ("Universidad Centroamericana José Simeón Cañas", "UCA", 600),
]

ONGS = [
    ("Fundación Costa Limpia (demo)", "Limpieza de playas y manglares del litoral salvadoreño."),
    ("Bosques Vivos SV (demo)", "Reforestación con especies nativas en zonas de recarga hídrica."),
    ("Red Recicla (demo)", "Acopio y clasificación de residuos valorizables con comunidades."),
]

# (título, tipo, ONG, lugar, departamento, lat, lng, horas, cupo)
LUGARES = [
    ("Limpieza de playa El Espino", TipoActividad.PLAYA, 0, "Playa El Espino, Jucuarán", "Usulután", 13.1660, -88.2720, 6, 40),
    ("Limpieza costera en Costa del Sol", TipoActividad.PLAYA, 0, "Playa Costa del Sol", "La Paz", 13.2970, -88.9180, 5, 50),
    ("Limpieza de playa San Diego", TipoActividad.PLAYA, 0, "Playa San Diego, La Libertad", "La Libertad", 13.4720, -89.2740, 5, 40),
    ("Reforestación en El Boquerón", TipoActividad.REFORESTACION, 1, "Parque Nacional El Boquerón", "La Libertad", 13.7340, -89.2880, 6, 30),
    ("Siembra de árboles en Cerro Verde", TipoActividad.REFORESTACION, 1, "Parque Nacional Cerro Verde", "Santa Ana", 13.8270, -89.6230, 7, 25),
    ("Limpieza de la ribera del lago Suchitlán", TipoActividad.RIO, 0, "Embalse Cerrón Grande, Suchitoto", "Cuscatlán", 13.9460, -89.0280, 5, 35),
    ("Limpieza del lago de Coatepeque", TipoActividad.RIO, 0, "Lago de Coatepeque", "Santa Ana", 13.8640, -89.5450, 5, 30),
    ("Jornada de acopio de reciclables", TipoActividad.RECICLAJE, 2, "Plaza Libertad, San Salvador", "San Salvador", 13.6980, -89.1910, 4, 60),
    ("Taller de separación de residuos", TipoActividad.EDUCACION, 2, "Centro Escolar de Antiguo Cuscatlán", "La Libertad", 13.6750, -89.2470, 3, 30),
]

NOMBRES = ["Ana", "Carlos", "María", "José", "Daniela", "Luis", "Sofía", "Diego", "Valeria", "Andrés", "Camila", "Jorge"]
APELLIDOS = ["Martínez", "Hernández", "López", "Rivas", "Castillo", "Flores", "Ramírez", "Mejía", "Portillo", "Alvarado"]


class Command(BaseCommand):
    help = "Carga datos de demostración."

    def add_arguments(self, parser):
        parser.add_argument("--solo-si-vacia", dest="solo_si_vacia", action="store_true")

    @transaction.atomic
    def handle(self, *args, solo_si_vacia=False, **opts):
        if solo_si_vacia and Actividad.objects.exists():
            self.stdout.write("Ya hay datos; no se cargan datos demo.")
            return
        random.seed(2026)
        clave = os.environ.get("DEMO_PASSWORD", "HuellaVerde2026!")
        ahora = timezone.now()

        unis = [
            Universidad.objects.get_or_create(nombre=n, defaults={"siglas": s, "horas_requeridas": h, "verificada": True})[0]
            for n, s, h in UNIVERSIDADES
        ]
        ongs = [
            Organizacion.objects.get_or_create(nombre=n, defaults={"descripcion": d, "verificada": True})[0]
            for n, d in ONGS
        ]

        def usuario(username, rol, nombre, apellido, **extra):
            u, creado = Usuario.objects.get_or_create(
                username=username,
                defaults={"rol": rol, "first_name": nombre, "last_name": apellido,
                          "email": f"{username}@demo.huellaverde.sv", **extra},
            )
            if creado:
                u.set_password(clave)
                u.save()
            return u

        admin = usuario("admin", Rol.ADMIN, "Administrador", "Huella Verde", is_staff=True, is_superuser=True)
        usuario("ong.costa", Rol.ONG, "Coordinación", "Costa Limpia", organizacion=ongs[0])
        usuario("ong.bosques", Rol.ONG, "Coordinación", "Bosques Vivos", organizacion=ongs[1])
        usuario("ong.recicla", Rol.ONG, "Coordinación", "Red Recicla", organizacion=ongs[2])
        usuario("coord.ujmd", Rol.COORDINADOR, "Proyección", "Social UJMD", universidad=unis[0])

        estudiantes = []
        for i in range(24):
            n, a = NOMBRES[i % len(NOMBRES)], APELLIDOS[(i * 3) % len(APELLIDOS)]
            uni = unis[i % len(unis)]
            estudiantes.append(
                usuario(f"estudiante{i + 1}", Rol.VOLUNTARIO, n, a, universidad=uni, carnet=f"{uni.siglas}-{2023000 + i:07d}")
            )

        # Actividades pasadas (cerradas, con impacto) y futuras (abiertas)
        for idx, (titulo, tipo, o, lugar, depto, lat, lng, horas, cupo) in enumerate(LUGARES):
            for pasada in (True, False):
                dias = -(60 - idx * 6) if pasada else (3 + idx * 4)
                inicio = timezone.localtime(ahora + timedelta(days=dias)).replace(hour=7, minute=0, second=0, microsecond=0)
                act = Actividad.objects.create(
                    organizacion=ongs[o], titulo=titulo, tipo=tipo, lugar=lugar, departamento=depto,
                    descripcion=f"{titulo}. Lleva agua, gorra, bloqueador y ropa cómoda. La ONG proporciona guantes, "
                                "bolsas y herramientas. Punto de reunión en la entrada principal.",
                    inicio=inicio, fin=inicio + timedelta(hours=horas), latitud=lat, longitud=lng,
                    radio_metros=400, cupo=cupo, horas=Decimal(horas),
                    estado=Actividad.Estado.CERRADA if pasada else Actividad.Estado.PUBLICADA,
                )
                participantes = random.sample(estudiantes, random.randint(8, 16) if pasada else random.randint(3, 9))
                for est in participantes:
                    ins = Inscripcion.objects.create(actividad=act, voluntario=est)
                    if pasada:
                        entrada = inicio + timedelta(minutes=random.randint(-20, 15))
                        salida = act.fin - timedelta(minutes=random.randint(0, 40))
                        ins.entrada, ins.entrada_lat, ins.entrada_lng, ins.entrada_distancia_m = entrada, lat, lng, random.randint(5, 150)
                        ins.salida, ins.salida_lat, ins.salida_lng, ins.salida_distancia_m = salida, lat, lng, random.randint(5, 150)
                        ins.validada = True
                        ins.horas_validadas = Decimal(str(ins.horas_sugeridas))
                        ins.validada_en = act.fin
                        ins.save()
                        Certificado.objects.create(inscripcion=ins)
                if pasada:
                    n = len(participantes)
                    ResultadoImpacto.objects.create(
                        actividad=act,
                        basura_kg=Decimal(n * random.randint(8, 18)) if tipo in (TipoActividad.PLAYA, TipoActividad.RIO) else 0,
                        reciclable_kg=Decimal(n * random.randint(5, 12)) if tipo != TipoActividad.REFORESTACION else 0,
                        arboles=n * random.randint(6, 12) if tipo == TipoActividad.REFORESTACION else 0,
                        metros_limpios=n * random.randint(40, 90) if tipo in (TipoActividad.PLAYA, TipoActividad.RIO) else 0,
                    )

        impacto.invalidar()
        self.stdout.write(self.style.SUCCESS(
            f"Datos demo cargados. Usuarios: admin, ong.costa, ong.bosques, ong.recicla, coord.ujmd, "
            f"estudiante1…estudiante24. Contraseña: {'(DEMO_PASSWORD)' if 'DEMO_PASSWORD' in os.environ else clave}"
        ))
        if admin.mfa_activo is False:
            self.stdout.write("El admin, las ONG y el coordinador configurarán MFA en su primer inicio de sesión.")
