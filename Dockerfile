# Imagen de Huella Verde SV: Django + gunicorn.
# Uso local:   docker compose up --build   → http://localhost:8000
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Primero solo las dependencias: Docker reutiliza esta capa mientras
# requirements.txt no cambie, y las reconstrucciones son rápidas.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Los estáticos se generan dentro de la imagen (con hash en el nombre).
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput -v0

# Usuario sin privilegios: si alguien compromete la app no es root.
RUN useradd --system --uid 1000 app && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/')" || exit 1

ENTRYPOINT ["sh", "/app/scripts/docker-entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "30", "--access-logfile", "-"]
