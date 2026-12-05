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
4. **Application Load Balancer** con revisión de salud a `/health/` cada 5 s.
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

---

## 13. Cuentas para entrar al sitio

| Usuario | Rol | Qué ve | Segundo factor |
|---|---|---|---|
| `estudiante1` … `estudiante24` | Voluntario (usuario normal) | Mapa, inscripción, mis horas, certificados | No (opcional) |
| `ong.costa`, `ong.bosques`, `ong.recicla` | ONG | Crear actividades, QR, validar horas | Sí, obligatorio |
| `coord.ujmd` | Coordinador | Horas de sus estudiantes, CSV, token de API | Sí, obligatorio |
| `admin` | Administrador | Panel de impacto y `/admin/` de Django | Sí, obligatorio |

La contraseña de todos es la variable `DEMO` que se generó al desplegar. En CloudShell:

```bash
grep DEMO ~/secretos.env
```

También pueden crear un estudiante nuevo con **Soy estudiante** en la página de inicio.

La primera vez que entran con `admin`, una ONG o el coordinador, el sitio muestra un QR. Escanéenlo con
Google Authenticator o Microsoft Authenticator en el celular de quien vaya a presentar y escriban el
código. Desde entonces cada inicio de sesión pide contraseña + código de 6 dígitos.

**Si alguien pierde el celular:** desde una sesión de administrador en `/admin/` → Usuarios → editar →
desmarcar *MFA activo*; la próxima vez el sitio pedirá configurarlo de nuevo.

---

## 14. Prueba de redundancia: apagar un servidor

Lo que pasa cuando un servidor se apaga:

1. **El balanceador** deja de mandarle tráfico cuando falla 2 revisiones de salud seguidas
   (revisa `/health/` cada 5 s, así que tarda unos 10 s).
2. **El grupo de autoescalado** (no el balanceador) ve que hay menos servidores sanos que el mínimo
   (2), termina el apagado y **lanza uno nuevo**, en la misma zona si puede.
3. El servidor nuevo descarga el código de GitHub, se prepara y entra al balanceador (unos 5 min).
   Mientras tanto el sitio sigue funcionando con el servidor de la otra zona.

**Cómo hacerlo en la defensa:**

```bash
# Terminal 1 (CloudShell): ver en vivo qué servidor responde
while true; do curl -s -o /dev/null -w "%{http_code} " https://www.huellaverde.atwppt.xyz/health/; \
  curl -s -D - -o /dev/null https://www.huellaverde.atwppt.xyz/health/ | grep -i x-served-by; sleep 1; done
```

Luego, en la consola: **EC2 → Instancias → elegir una `huellaverde-web` → Estado de la instancia →
Detener** (o **Terminar**). En **EC2 → Grupos de Auto Scaling → huellaverde-asg → Actividad** se ve
cómo se lanza el reemplazo.

**Resultado medido el 4 de diciembre de 2026, 22:54 hora de El Salvador (antes del ajuste a 5 s):** se detuvo `i-01ace840…`
(us-east-2a). Durante ~45 s algunas peticiones que iban a ese servidor fallaron (502) mientras el
balanceador lo detectaba; después todo el tráfico lo atendió el servidor de us-east-2b sin errores. A
los ~110 s el autoescalado lanzó el reemplazo en us-east-2a y a los **3 min 28 s** el servidor nuevo
(`i-0922d05e…`) ya atendía tráfico: otra vez dos servidores en dos zonas. En total fallaron 5 de 95
peticiones del monitor, todas en los primeros 45 s. Para acortar esa ventana se bajó la
revisión de salud a 5 s con 2 fallos (≈10 s).

> Por qué hay unos segundos de errores: apagar de golpe corta las conexiones que ese servidor estaba
> atendiendo, y el balanceador necesita unas revisiones para estar seguro de que el servidor cayó (no
> lo saca por un solo fallo para no reaccionar a una lentitud momentánea). Un retiro *ordenado* (por
> ejemplo, el reemplazo durante una actualización) no produce errores, porque el balanceador primero
> deja de enviarle tráfico y espera 30 s a que terminen las peticiones en curso.

---

## 15. ¿Y dos balanceadores?

Un Application Load Balancer **ya es redundante por dentro**: AWS lo ejecuta en varios nodos, uno por
zona de disponibilidad (en nuestro caso us-east-2a y us-east-2b), y si un nodo falla lo reemplaza
solo. Por eso, dentro de una misma región, poner un segundo balanceador no agrega disponibilidad real:
compartirían la misma región y el mismo grupo de servidores.

Donde sí tiene sentido un segundo balanceador es en **otra región**: un segundo stack completo (por
ejemplo en us-west-2) y Route 53 con **registros de conmutación por error (failover)** y una revisión
de salud. Si la región principal cae, Route 53 manda a los usuarios a la otra. Eso duplica casi todo el
costo y nuestra cuenta (plan gratuito) está limitada a una sola región, así que queda como mejora
documentada en el plan de recuperación.

---

## 16. Docker

**Git y Docker son cosas distintas y se complementan:**

- **Git / GitHub** = *control de versiones* (requisito de la materia): guarda la historia del código.
- **Docker** = *empaquetar* la aplicación con todo lo que necesita en una imagen que corre igual en
  cualquier máquina.

El proyecto incluye `Dockerfile` y `docker-compose.yml`:

```bash
docker compose up --build              # app + PostgreSQL + nginx → http://localhost:8000
docker compose up --build --scale web=3   # tres réplicas de la app balanceadas por nginx
```

En AWS desplegamos directamente en EC2 (IaaS) con nginx + gunicorn porque es lo que pide la materia y
lo más fácil de explicar. Con la imagen de Docker, los siguientes pasos naturales serían guardarla en
Amazon ECR y ejecutarla en las mismas EC2 (`docker run`) o en Amazon ECS.

---

## 17. Caché en memoria por bloques (Amazon ElastiCache)

La plantilla crea un nodo **ElastiCache Valkey** (`cache.t3.micro`, cifrado en tránsito y en
reposo) en las subredes privadas; solo acepta conexiones del grupo de seguridad de los servidores
web. Cada servidor recibe `REDIS_URL=rediss://…` en `/opt/huellaverde/env`.

Qué se guarda (ver `voluntariado/cache_bloques.py`):

| Bloque | Dónde | Se invalida cuando |
|---|---|---|
| Portada con el QR de muestra | Inicio | cada hora |
| Franja de impacto, tabla por ODS | Inicio e Impacto | cambia una actividad, inscripción, resultado o certificado |
| Puntos del mapa (resultado de consulta) | Actividades | igual |
| Tarjetas de actividades (HTML) | Inicio y Actividades | igual |
| Sesiones (`cached_db`) | Todas | al cerrar sesión |

No se guarda la página completa: la barra de navegación (usuario, token CSRF) y el pie (servidor
que respondió) se arman en cada visita.

Demostración:

```bash
curl -sI https://www.huellaverde.atwppt.xyz/ | grep -iE "x-db-queries|server-timing"   # 1.ª vez: ~23
curl -sI https://www.huellaverde.atwppt.xyz/ | grep -iE "x-db-queries|server-timing"   # luego: 0
```

Si ElastiCache no responde (tiempo máximo 0.5 s), Django ignora el error y arma la página desde
la base de datos: el sitio sigue funcionando, solo más lento. Para desactivarla:
`EnableCache=false` en el stack.

## 18. Certificado HTTPS (AWS Certificate Manager)

- Certificado público para `huellaverde.atwppt.xyz` y `*.huellaverde.atwppt.xyz`, creado por la
  plantilla y validado por DNS: en GoDaddy el subdominio `huellaverde` está delegado a Route 53
  con registros NS, y CloudFormation escribe ahí el CNAME de validación.
- Está en el listener 443 del balanceador; la clave privada nunca sale de AWS.
- Dura 198 días y ACM lo renueva solo 45 días antes de vencer, mientras exista el CNAME.
- CloudFront solo acepta certificados de us-east-1; en us-east-2 los estáticos usan el dominio
  `*.cloudfront.net`.
- Verificarlo:
  `echo | openssl s_client -connect www.huellaverde.atwppt.xyz:443 -servername www.huellaverde.atwppt.xyz 2>/dev/null | openssl x509 -noout -issuer -subject -dates`
