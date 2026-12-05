# Huella Verde SV

Plataforma web de **voluntariado ambiental con horas sociales verificables** para El Salvador.
Las ONG ambientales publican actividades (limpiezas de playa, reforestación, reciclaje), los
estudiantes se inscriben, registran su asistencia con un **QR que cambia cada 30 segundos** más
la **ubicación del teléfono**, la ONG valida las horas y registra el impacto ambiental, y el
estudiante descarga un **certificado PDF con código verificable** públicamente.

ODS: 13 (acción por el clima), 14 (vida submarina), 15 (ecosistemas terrestres); apoyo: 4.7 y 17.

## Arquitectura en AWS (resumen)

```
Usuario ──HTTPS──► CloudFront (CDN + caché) ──► AWS WAF
                        │  encabezado secreto X-Origin-Verify
                        ▼
              Application Load Balancer (2 zonas)
                 │                      │
        EC2 (zona A)            EC2 (zona B)      ◄── Auto Scaling 2–4 (CPU 50 %)
        nginx + gunicorn        nginx + gunicorn
                 └──────────┬───────────┘
                            ▼
              Amazon RDS PostgreSQL (subred privada)
              respaldos automáticos 7 días + PITR + copia a us-west-2
```

Toda la infraestructura está en `infra/huellaverde.yaml` (CloudFormation).

## Requisitos de la materia → dónde se cumplen

| Requisito | Implementación |
|---|---|
| IaaS + dominio | EC2 en VPC propia; dominio en Route 53 → CloudFront |
| Control de versiones | Git + GitHub; las instancias se despliegan clonando el repositorio |
| API | REST `/api/v1/` (DRF) con documentación Swagger en `/api/docs/` (solo administradores) |
| Balanceo de carga | Application Load Balancer |
| Arquitectura redundante | 2 zonas de disponibilidad, mínimo 2 servidores |
| Autoescalado | Auto Scaling Group, política de seguimiento de CPU al 50 % |
| Respaldo y DR | RDS: respaldo diario 7 días + recuperación a un punto en el tiempo; snapshot manual copiado a otra región; infraestructura reproducible con CloudFormation |
| HTTPS | Certificado ACM en CloudFront y en el balanceador; HSTS |
| WAF | AWS WAF con reglas administradas (OWASP comunes, SQLi, entradas maliciosas, reputación IP) y límites por IP |
| MFA | TOTP (Google/Microsoft Authenticator) obligatorio para ONG, coordinadores y administradores |
| Caché y CDN | CloudFront; estáticos con hash y caché de 1 año; API pública con caché de 60 s; caché de Django en BD |

## Ejecutar en local

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py preparar_bd --demo
python manage.py actividad_demo
python manage.py runserver
```

Usuarios demo (contraseña `HuellaVerde2026!`): `admin`, `ong.costa`, `ong.bosques`, `ong.recicla`,
`coord.ujmd`, `estudiante1` … `estudiante24`. Las cuentas de ONG, coordinador y admin piden
configurar MFA en el primer inicio de sesión.

Pruebas automáticas: `python manage.py test` (14 pruebas: MFA, QR rotativo, flujo completo, API).

Con Docker: `docker compose up --build` (app + PostgreSQL + nginx) → http://localhost:8000.

## Despliegue

Ver `docs/GUIA_DESPLIEGUE.md`.
