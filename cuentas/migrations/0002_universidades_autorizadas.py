"""Carga las 24 universidades autorizadas por el MINEDUCYT.

Fuente: listado oficial de instituciones de educación superior legalmente
establecidas y autorizadas para funcionar (MINEDUCYT), contrastado con
directorios vigentes en 2026. Las horas de servicio social las fija cada
universidad; se carga 500 como valor inicial y el administrador puede
ajustarlas en /admin/. Si la universidad ya existe, no se modifica.
"""
from django.db import migrations

UNIVERSIDADES = [
    # (nombre, siglas, horas de servicio social)
    ("Universidad de El Salvador", "UES", 500),
    ("Universidad Albert Einstein", "UAE", 500),
    ("Universidad Autónoma de Santa Ana", "UNASA", 500),
    ("Universidad Católica de El Salvador", "UNICAES", 500),
    ("Universidad Centroamericana José Simeón Cañas", "UCA", 600),
    ("Universidad Cristiana de las Asambleas de Dios", "UCAD", 500),
    ("Universidad de Oriente", "UNIVO", 500),
    ("Universidad de Sonsonate", "USO", 500),
    ("Universidad Don Bosco", "UDB", 500),
    ("Universidad Dr. Andrés Bello", "UNAB", 500),
    ("Universidad Dr. José Matías Delgado", "UJMD", 500),
    ("Universidad Evangélica de El Salvador", "UEES", 500),
    ("Universidad Francisco Gavidia", "UFG", 500),
    ("Universidad Gerardo Barrios", "UGB", 500),
    ("Universidad Luterana Salvadoreña", "ULS", 500),
    ("Universidad Modular Abierta", "UMA", 500),
    ("Universidad Monseñor Oscar Arnulfo Romero", "UMOAR", 500),
    ("Universidad Nueva San Salvador", "UNSSA", 500),
    ("Universidad Panamericana", "UPAN", 500),
    ("Universidad Pedagógica de El Salvador", "UPED", 500),
    ("Universidad Politécnica de El Salvador", "UPES", 500),
    ("Universidad Salvadoreña Alberto Masferrer", "USAM", 500),
    ("Universidad Técnica Latinoamericana", "UTLA", 500),
    ("Universidad Tecnológica de El Salvador", "UTEC", 500),
]


def cargar(apps, schema_editor):
    Universidad = apps.get_model("cuentas", "Universidad")
    for nombre, siglas, horas in UNIVERSIDADES:
        Universidad.objects.get_or_create(
            nombre=nombre, defaults={"siglas": siglas, "horas_requeridas": horas, "verificada": True}
        )


class Migration(migrations.Migration):
    dependencies = [("cuentas", "0001_initial")]
    operations = [migrations.RunPython(cargar, migrations.RunPython.noop)]
