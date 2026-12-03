from django.conf import settings


def sitio(request):
    return {
        "INSTANCE_ID": settings.INSTANCE_ID,
        "INSTANCE_AZ": settings.INSTANCE_AZ,
        "SITE_URL": settings.SITE_URL,
    }
