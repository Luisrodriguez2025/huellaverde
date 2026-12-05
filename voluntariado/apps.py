from django.apps import AppConfig


class VoluntariadoConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "voluntariado"

    def ready(self):
        from . import signals  # noqa: F401  (registra la invalidación de caché)
