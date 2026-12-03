# Guía de despliegue y operación — Huella Verde SV

Esta guía lleva la aplicación desde tu computadora hasta AWS, explicando **qué hace cada paso y por
qué**. Tiempo estimado: 1 h de trabajo + 25–35 min de espera mientras AWS crea los recursos.

> **Despliegue real del equipo:** cuenta de AWS con plan gratuito, región **us-east-2 (Ohio)**,
> sitio en **https://www.huellaverde.atwppt.xyz** (subdominio delegado desde GoDaddy a Route 53),
> repositorio **https://github.com/Luisrodriguez2025/huellaverde**. Los secretos se generaron en
> CloudShell y están en `~/secretos.env` (no están en el repositorio).
>
> La plantilla funciona en dos modos según la región:
> - **us-east-1:** CloudFront es la puerta de entrada y el WAF va en CloudFront; el balanceador solo
>   acepta tráfico de CloudFront con un encabezado secreto.
> - **Otra región (nuestro caso, us-east-2):** el dominio apunta al balanceador con HTTPS, el WAF va
>   asociado al balanceador y CloudFront entrega los archivos estáticos (CSS, JS, fuentes, imágenes).
>   Las cuentas del plan gratuito nuevo de AWS están fijadas a una región, por eso usamos este modo.
>
> En AWS Academy Learner Lab escriba `LabInstanceProfile` en el parámetro del mismo nombre (allí no se
> pueden crear roles); en una cuenta normal déjelo vacío y la plantilla crea los roles.

---

## 0. Antes de empezar

| Necesitas | Para qué |
|---|---|
| Learner Lab iniciado (botón **Start Lab**, círculo verde) | Acceso a la consola de AWS |
| Cuenta de GitHub | Control de versiones; los servidores descargan el código de ahí |
| Git instalado en tu PC | Subir el código |
| (Recomendado) un dominio barato | Que el sitio tenga dirección propia, p. ej. `www.huellaverde.xyz` |

---

## 1. Subir el código a GitHub (control de versiones)

1. En GitHub: **New repository** → nombre `huellaverde` → **Public** → sin README → *Create*.
2. En tu PC, dentro de la carpeta del proyecto:

```bash
git init -b main          # si la carpeta aún no es un repositorio
git add .
git commit -m "Huella Verde SV: versión inicial"
git remote add origin https://github.com/TU_USUARIO/huellaverde.git
git push -u origin main
```

**¿Por qué público?** Cada servidor nuevo que crea el autoescalado ejecuta `git clone` al
arrancar. Un repositorio público no necesita credenciales. No hay secretos en el código: las
contraseñas viajan como parámetros cifrados (`NoEcho`) de CloudFormation.

Buenas prácticas para la defensa: trabajen en ramas (`git checkout -b feature/mapa`), abran *pull
requests* y hagan *merge* a `main`. El historial de commits es evidencia del requisito.

---

## 2. Dominio

**Lo que hicimos:** el dominio `atwppt.xyz` está en GoDaddy y ya se usa para otras cosas, así que no
cambiamos sus servidores DNS. Creamos en Route 53 la zona `huellaverde.atwppt.xyz` y en GoDaddy
agregamos 4 registros **NS** con nombre `huellaverde` apuntando a los 4 servidores de esa zona. Eso
*delega* solo el subdominio a AWS. En la plantilla: `DomainName=huellaverde.atwppt.xyz`.

**Con un dominio nuevo:**

El requisito dice "accesible a través de un dominio". Opción recomendada:

1. Compra un dominio barato (`.xyz`, `.site`, `.online` suelen costar entre $1 y $3 el primer año)
   en Namecheap, Porkbun o similar.
2. En AWS: **Route 53 → Hosted zones → Create hosted zone** → escribe el dominio (`huellaverde.xyz`)
   → *Public hosted zone*.
3. Copia los 4 servidores **NS** que muestra la zona (ej. `ns-123.awsdns-45.com`).
4. En el panel del registrador: *Nameservers → Custom DNS* → pega los 4 NS. La propagación tarda de
   minutos a unas horas.
5. Anota el **Hosted zone ID** (empieza con `Z…`).

Con eso, CloudFormation crea solo: el certificado HTTPS (ACM, validado por DNS), los registros
`www` y `origin`, y conecta todo.

**Sin dominio:** deja vacíos `HostedZoneId` y `DomainName`. El sitio quedará en
`https://dxxxx.cloudfront.net` (también es HTTPS). Puedes agregar el dominio después actualizando el
stack.

---

## 3. Generar los secretos

```bash
./scripts/generar_secretos.sh
```

Te da tres valores aleatorios (solo letras y números). Guárdalos en un lugar seguro:

- `DjangoSecretKey`: firma las sesiones y los tokens CSRF.
- `DBPassword`: contraseña del usuario `hvadmin` de PostgreSQL.
- `OriginSecret`: valor que CloudFront agrega a cada petición. El balanceador **rechaza con 403**
  todo lo que no lo trae, así nadie puede saltarse el WAF entrando directo al balanceador.

---

## 4. Crear la infraestructura (CloudFormation)

1. Consola → **CloudFormation → Create stack → With new resources**.
2. *Upload a template file* → `infra/huellaverde.yaml` → Next.
3. Stack name: `huellaverde`. Parámetros:

| Parámetro | Valor |
|---|---|
| GitRepoUrl | `https://github.com/TU_USUARIO/huellaverde.git` |
| DjangoSecretKey / DBPassword / OriginSecret | los del paso 3 |
| HostedZoneId / DomainName | los del paso 2 (o vacíos) |
| MinInstances / MaxInstances | 2 / 4 |
| DBMultiAZ | `false` en Learner Lab (no lo permite) |
| EnableWAF | `true` |
| EnableAwsBackup | `false` (prueben `true` en una actualización si su cuenta lo permite) |

4. Next → en *Stack failure options* elige **Preserve successfully provisioned resources** (si algo
   falla no se borra todo y puedes revisar el error) → Next → **Submit**.
5. Espera `CREATE_COMPLETE` (25–35 min). Lo más lento es CloudFront y RDS.

**¿Qué está creando, en orden?**

1. **VPC** con 2 subredes públicas (balanceador y servidores) y 2 privadas (base de datos) en dos
   zonas de disponibilidad distintas.
2. **Grupos de seguridad** encadenados: Internet → solo CloudFront → balanceador → servidores →
   base de datos. Cada capa solo acepta tráfico de la anterior. No hay puerto SSH abierto.
3. **RDS PostgreSQL** en subred privada, cifrado, con respaldo automático diario (7 días) que permite
   restaurar a cualquier segundo de esa ventana.
4. **Application Load Balancer** con revisión de salud a `/health/` cada 15 s.
5. **AWS WAF** con 6 reglas (ver sección 7).
6. **CloudFront** con 4 comportamientos de caché.
7. **Launch Template + Auto Scaling Group**: cada servidor instala Python, clona el repositorio,
   prepara la base de datos y levanta nginx + gunicorn. Cuando está sano envía una señal
   (`cfn-signal`); si algo falla, CloudFormation lo detecta y revierte.
8. **Alarmas de CloudWatch**: servidores no saludables, errores 5xx y CPU alta de la base de datos.

---

## 5. Verificar que todo funciona

En la pestaña **Outputs** del stack:

- `SitioWeb`: abre la URL. Debe cargar con candado HTTPS.
- `BalanceadorDNS`: ábrelo. Debe decir **"Acceso directo no permitido" (403)**. Eso demuestra que
  solo se entra por CloudFront + WAF.

Desde una terminal:

```bash
./scripts/ver_balanceo.sh https://www.tudominio.xyz
# X-Served-By: i-0a1b... (us-east-1a)
# X-Served-By: i-0c2d... (us-east-1b)   <- el balanceador reparte entre zonas

curl -sI https://www.tudominio.xyz/static/css/app.<hash>.css | grep -i -E "x-cache|cache-control"
# x-cache: Hit from cloudfront           <- servido desde la CDN, sin tocar los servidores
# cache-control: max-age=315360000, public, immutable
```

El pie de cada página también muestra qué servidor la atendió.

---

## 6. Primer uso

1. Entra con `admin` / la `DemoPassword`. Te pedirá **activar MFA**: escanea el QR con Google
   Authenticator o Microsoft Authenticator y escribe el código.
2. Haz lo mismo con `ong.recicla` y `coord.ujmd`.
3. Para la demostración en vivo, crea una actividad en curso en el lugar de la defensa: entra como
   ONG → *Nueva actividad* → marca el aula en el mapa con fecha de hoy. (Alternativa por terminal en
   una instancia: `python manage.py actividad_demo --lat 13.67 --lng -89.25`).

---

## 7. Cómo se cumple cada requisito (para explicar en la defensa)

**Alta disponibilidad**
- *Balanceo*: el ALB reparte peticiones con el algoritmo "menos peticiones pendientes".
- *Redundancia*: mínimo 2 servidores en 2 zonas (edificios de datos distintos). Si una zona cae,
  la otra sigue atendiendo. Las sesiones se guardan en la base de datos, no en el servidor, así que
  a un usuario no le importa qué servidor lo atiende.
- *Autoescalado*: si la CPU promedio supera 50 %, se agregan servidores (hasta 4); cuando baja, se
  retiran. Si un servidor falla la revisión de salud, se reemplaza solo.
- *Respaldo y recuperación*: ver sección 8.

**Seguridad**
- *HTTPS*: certificado de ACM en CloudFront (TLS 1.2+) y del CloudFront al balanceador; HSTS obliga
  al navegador a usar siempre HTTPS. HTTP se redirige a HTTPS.
- *WAF* (reglas en orden):
  1. Máximo 100 peticiones por IP cada 5 min a `/cuentas/` (contra adivinar contraseñas).
  2. Máximo 2000 peticiones por IP cada 5 min en todo el sitio (contra inundaciones).
  3. Lista de IP con mala reputación (AWS).
  4. Reglas comunes OWASP (XSS, rutas sospechosas, cuerpos gigantes).
  5. Entradas maliciosas conocidas (p. ej. Log4Shell).
  6. Inyección SQL.
- *MFA*: códigos TOTP de 6 dígitos que cambian cada 30 s. Obligatorio para ONG, coordinadores y
  administradores (son quienes validan horas y ven datos de estudiantes); opcional para estudiantes.
  Tras 5 códigos incorrectos se cierra el intento.
- Extra: base de datos privada y cifrada, sin SSH, IMDSv2, contraseñas de 10+ caracteres, CSRF,
  cookies seguras, encabezados de seguridad.

**Rendimiento**
- *CDN*: CloudFront entrega desde ubicaciones cercanas al usuario y comprime (gzip/brotli).
- *Caché de recursos*: CSS/JS/imágenes llevan un hash en el nombre y se guardan 1 año en CloudFront
  y en el navegador. La API pública (`/api/v1/impacto/`, `/api/v1/actividades/`) se guarda 60 s en
  CloudFront. Dentro de Django, los indicadores de impacto se guardan 2 min en una caché compartida.

**API**: `GET /api/v1/actividades/`, `/api/v1/actividades/{id}/`, `/api/v1/certificados/{codigo}/`,
`/api/v1/impacto/` (públicas) y `/api/v1/universidad/horas/` (token del coordinador). Swagger en
`/api/docs/`.

---

## 8. Plan de respaldo y recuperación ante desastres

| Escenario | Qué pasa / qué hacer | RTO (tiempo) | RPO (datos perdidos) |
|---|---|---|---|
| Falla un servidor | El ALB deja de enviarle tráfico y el autoescalado lo reemplaza solo | ~5 min (sin interrupción para el usuario) | 0 |
| Falla una zona completa | El servidor de la otra zona sigue atendiendo; el autoescalado lanza otro | ~5 min | 0 |
| Error humano borra datos | `scripts/restaurar_punto_en_el_tiempo.sh 15` restaura la BD a hace 15 min | ~20 min | ≤ 5 min |
| Falla la base de datos | En producción, Multi-AZ conmuta solo al standby (60–120 s). En Learner Lab: restaurar del respaldo | 2 min / ~20 min | 0 / ≤ 5 min |
| Se pierde la región | Snapshot copiado a us-west-2 (`scripts/respaldo_y_copia_dr.sh`) + crear el mismo stack allá | ~1–2 h | hasta el último snapshot copiado |
| Se borra el código | GitHub conserva todo el historial | minutos | 0 |

Respaldos: automático diario de RDS (7 días, recuperación a cualquier segundo), snapshot final al
borrar el stack (`DeletionPolicy: Snapshot`), snapshot manual copiado a otra región, y opcional
AWS Backup diario con retención de 35 días.

**Prueba de restauración**: hagan una antes de la defensa y anoten cuánto tardó: es el mejor
argumento de que el plan funciona.

---

## 9. Pruebas para la defensa

- **Autoescalado**: Consola EC2 → selecciona una instancia → *Connect → Session Manager* →
  `bash /opt/huellaverde/app/scripts/estresar_cpu.sh`. Hazlo en ambas. En 3–5 min verás en
  *Auto Scaling Groups → Activity* que se lanzan servidores nuevos.
- **Autorreparación**: termina una instancia a mano; el sitio sigue funcionando y en ~5 min aparece
  otra.
- **WAF**: `curl "https://www.tudominio.xyz/actividades/?q=1%27%20OR%201=1--"` → 403 de WAF.
  En la consola de WAF → *Sampled requests* se ve la petición bloqueada.
- **Acceso directo bloqueado**: abrir `BalanceadorDNS` → 403.

---

## 10. Actualizar la aplicación

```bash
git push origin main
aws autoscaling start-instance-refresh --auto-scaling-group-name huellaverde-asg \
  --preferences MinHealthyPercentage=50,InstanceWarmup=300
```

El autoescalado reemplaza los servidores uno por uno con el código nuevo, sin apagar el sitio.

---

## 11. Learner Lab: cuidado con el crédito

- Al terminar la sesión (4 h) el laboratorio **detiene** EC2 y RDS. Al volver a iniciarlo arrancan
  de nuevo; si el autoescalado ve un servidor no saludable lo reemplaza. Inicien el lab **1 hora
  antes** de la defensa y verifiquen el sitio.
- Costo aproximado con todo encendido: ~US$ 2–3 por día. CloudFront, WAF y Route 53 cobran aunque
  el lab esté detenido, pero son centavos al día.
- Al terminar el curso: **CloudFormation → Delete stack** (deja un snapshot final de la BD) y borra
  la zona de Route 53.

## 12. Si algo falla

| Síntoma | Causa probable | Solución |
|---|---|---|
| Stack en `ROLLBACK` en *AutoScalingGroup* | El arranque del servidor falló | Volver a crear con `MinInstances` y revisar `/var/log/huellaverde-arranque.log` vía Session Manager antes de que se revierta |
| Falla `WebACL` | La cuenta no permite WAF | Crear el stack con `EnableWAF=false` y documentarlo |
| Falla `Certificate` (se queda esperando) | Los NS del dominio aún no apuntan a Route 53 | Esperar la propagación; verificar con `nslookup -type=NS tudominio.xyz` |
| 400 Bad Request | Host no permitido | Revisar `DJANGO_ALLOWED_HOSTS` en `/opt/huellaverde/env` |
| 403 al entrar por la URL de CloudFront | `OriginSecret` distinto | Actualizar el stack con el mismo valor |
