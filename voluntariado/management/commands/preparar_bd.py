"""Prepara la base de datos al arrancar una instancia.

Cuando el autoescalado lanza varias instancias a la vez, todas intentarían
migrar la base al mismo tiempo. Con un "advisory lock" de PostgreSQL solo una
migra; las demás esperan su turno y encuentran todo listo.
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection

CANDADO = 20261205


class Command(BaseCommand):
    help = "Migra, crea la tabla de caché y carga datos demo (con candado entre instancias)."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Cargar datos de demostración si la BD está vacía.")

    def handle(self, *args, **opts):
        es_pg = connection.vendor == "postgresql"
        if es_pg:
            with connection.cursor() as c:
                self.stdout.write("Esperando candado de migración…")
                c.execute("SELECT pg_advisory_lock(%s)", [CANDADO])
        try:
            call_command("migrate", interactive=False, verbosity=1)
            call_command("createcachetable", verbosity=0)
            if opts["demo"]:
                call_command("datos_demo", solo_si_vacia=True)
        finally:
            if es_pg:
                with connection.cursor() as c:
                    c.execute("SELECT pg_advisory_unlock(%s)", [CANDADO])
        self.stdout.write(self.style.SUCCESS("Base de datos lista."))
