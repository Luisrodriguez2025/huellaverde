W,H=1800,1080
C={"net":"#8C4FFF","sec":"#DD344C","cmp":"#ED7100","db":"#C925D1","mgmt":"#E7157B","sto":"#7AA116","ext":"#232F3E"}
out=[]
def a(s): out.append(s)
def comp(x,y,w,h,cat,abbr,name,sub,num=None,dashed=False,sub2=None):
    d=' stroke-dasharray="6 5"' if dashed else ''
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{C[cat]}" stroke-width="1.6"{d}/>')
    a(f'<rect x="{x+10}" y="{y+(h-40)/2}" width="40" height="40" rx="6" fill="{C[cat]}"/>')
    fs=13 if len(abbr)<=3 else 11
    a(f'<text x="{x+30}" y="{y+h/2+4.5}" text-anchor="middle" style="font-size:{fs}px;font-weight:800;fill:#fff">{abbr}</text>')
    ty=y+h/2-(9 if sub2 else 3)
    a(f'<text x="{x+60}" y="{ty}" class="n">{name}</text>')
    a(f'<text x="{x+60}" y="{ty+18}" class="s">{sub}</text>')
    if sub2: a(f'<text x="{x+60}" y="{ty+34}" class="s">{sub2}</text>')
    if num: badge(x,y,num)
def badge(x,y,num):
    a(f'<circle cx="{x}" cy="{y}" r="13" fill="#232F3E" stroke="#fff" stroke-width="2"/><text x="{x}" y="{y+4.5}" text-anchor="middle" style="font-size:13px;font-weight:800;fill:#fff">{num}</text>')
def group(x,y,w,h,label,color,fill="none",dash=False,lw=1.6):
    d=' stroke-dasharray="7 5"' if dash else ''
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{color}" stroke-width="{lw}"{d}/>')
    a(f'<rect x="{x}" y="{y}" width="{len(label)*7.2+22}" height="22" fill="{color}"/><text x="{x+10}" y="{y+15.5}" style="font-size:12.5px;font-weight:700;fill:#fff">{label}</text>')
def arrow(d,dashed=False,thin=False):
    cls="dl" if dashed else ("lt" if thin else "ln")
    a(f'<path d="{d}" class="{cls}"/>')
def lab(x,y,t,anchor="start",bg=True):
    if bg:
        w=len(t)*6.6+12
        bx = x-6 if anchor=="start" else (x-w/2 if anchor=="middle" else x-w+6)
        a(f'<rect x="{bx}" y="{y-13}" width="{w}" height="18" rx="4" fill="#fff" opacity=".92"/>')
    a(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="l">{t}</text>')

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
a('''<defs><marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#232F3E"/></marker>
<marker id="g" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#7d8790"/></marker>
<style>text{font-family:Figtree,Inter,Arial,sans-serif}.n{font-size:15px;font-weight:700;fill:#16191f}.s{font-size:12px;fill:#545b64}.l{font-size:12px;font-weight:600;fill:#232F3E}
.ln{stroke:#232F3E;stroke-width:2;fill:none;marker-end:url(#m)}.lt{stroke:#232F3E;stroke-width:1.3;fill:none;marker-end:url(#m);opacity:.75}.dl{stroke:#7d8790;stroke-width:1.5;stroke-dasharray:6 5;fill:none;marker-end:url(#g)}
.lt1{font-size:13px;font-weight:700;fill:#16191f}.lt2{font-size:12px;fill:#545b64}</style></defs>
<rect width="100%" height="100%" fill="#fff"/>''')
a('<text x="30" y="44" style="font-size:26px;font-weight:800;fill:#0f4c3a">Huella Verde SV · Diagrama de arquitectura de referencia en AWS</text>')
a('<text x="30" y="70" style="font-size:14px;fill:#545b64">Aplicación web Django en alta disponibilidad (2 zonas), con caché en memoria, CDN y seguridad en capas. Los números siguen el recorrido de una petición.</text>')

# columna izquierda (global / externo)
comp(40,110,190,110,"ext","USR","Usuarios","estudiantes, ONG,",num=None,sub2="coordinador, admin")
comp(50,280,170,80,"net","R53","Route 53","DNS del dominio",num=1)
comp(50,430,170,96,"net","CF","CloudFront","CDN de estáticos",num=8,sub2="CSS, JS, fuentes")
comp(50,880,170,90,"ext","GIT","GitHub","control de versiones",num=11)

# region
group(250,96,990,960,"AWS Cloud · Región us-east-2 (Ohio)","#232F3E",lw=1.4)
comp(330,146,165,84,"sec","ACM","Cert. Manager","TLS *.atwppt.xyz",num=2)
comp(510,146,165,84,"sec","WAF","AWS WAF","OWASP, SQLi, IP",num=3)
comp(690,146,165,84,"mgmt","CW","CloudWatch","alarmas + SNS",num=10)
comp(870,146,165,84,"sto","BK","AWS Backup","copias de la BD",num=9)
comp(1050,146,180,84,"mgmt","CFN","CloudFormation","infraestructura",num=12,sub2="como código")

group(270,240,950,800,"VPC 10.20.0.0/16","#8C4FFF")
comp(300,276,890,64,"net","ALB","Application Load Balancer (2 zonas)","HTTPS 443 con certificado ACM · HTTP→HTTPS · revisión de salud /health/ cada 5 s",num=4)
group(285,362,445,665,"Zona de disponibilidad A","#147EBA",dash=True)
group(745,362,460,665,"Zona de disponibilidad B","#147EBA",dash=True)
group(300,398,415,210,"Subred pública 10.20.1.0/24","#7AA116",fill="#f2f8ea")
group(760,398,430,210,"Subred pública 10.20.2.0/24","#7AA116",fill="#f2f8ea")
group(300,630,415,385,"Subred privada 10.20.11.0/24","#147EBA",fill="#eef5fb")
group(760,630,430,385,"Subred privada 10.20.12.0/24","#147EBA",fill="#eef5fb")
# ASG
a('<rect x="372" y="442" width="768" height="146" rx="10" fill="none" stroke="#ED7100" stroke-width="1.6" stroke-dasharray="8 5"/>')
comp(395,468,240,96,"cmp","EC2","EC2 t3.micro","nginx + gunicorn",sub2="Django 5.2 · AL2023")
comp(870,468,240,96,"cmp","EC2","EC2 t3.micro","nginx + gunicorn",sub2="Django 5.2 · AL2023")
badge(372,442,5)
lab(752,520,"Auto Scaling","middle"); lab(752,538,"2 a 4 · CPU 50 %","middle")
comp(380,680,270,104,"db","VK","ElastiCache (Valkey)","memoria compartida: consultas,",num=6,sub2="bloques HTML y sesiones · TLS")
comp(850,680,270,104,"db","RDS","RDS PostgreSQL","cifrada · respaldo automático",num=7,sub2="solo acepta a los servidores")
comp(380,860,270,90,"db","RDS","RDS en espera","Multi-AZ en producción",dashed=True)
comp(850,860,270,90,"db","VK","Réplica de caché","opcional en producción",dashed=True)

# flechas
arrow("M135,220 L135,276")
arrow("M230,165 C 275,165 262,300 296,300")
arrow("M28,190 C 10,250 10,470 46,476")
lab(18,420,"estáticos",bg=True)
arrow("M220,486 C 262,486 262,330 296,330"); lab(228,520,"origen /static/")
arrow("M412,230 L412,272",dashed=True)
arrow("M592,230 L592,272",dashed=True); lab(600,256,"asociado al ALB")
arrow("M515,340 L515,464")
arrow("M990,340 L990,464")
arrow("M515,564 L515,676")
arrow("M990,564 L990,676")
arrow("M600,564 C 640,640 880,610 905,676",thin=True)
arrow("M905,564 C 870,640 630,610 600,676",thin=True)
arrow("M952,230 C 1200,250 1205,690 1124,730",dashed=True); lab(1150,600,"copia diaria","middle")
arrow("M220,925 C 300,925 330,520 391,516",dashed=True); lab(232,955,"git clone al arrancar")

# leyenda numerada
lx=1262
a(f'<rect x="{lx}" y="96" width="518" height="960" rx="10" fill="#f6f8fa" stroke="#d5dbe1"/>')
a(f'<text x="{lx+22}" y="130" style="font-size:17px;font-weight:800;fill:#16191f">Recorrido y función de cada servicio</text>')
pasos=[
("Amazon Route 53","La zona alojada de atwppt.xyz (NS delegados desde GoDaddy)","resuelve www.huellaverde.atwppt.xyz al balanceador."),
("AWS Certificate Manager","Certificado público atwppt.xyz y *.atwppt.xyz, validado por DNS","en Route 53 y renovado automáticamente; vive en el ALB."),
("AWS WAF","Web ACL regional en el ALB: reglas administradas (OWASP,","SQLi, IP de mala reputación) y límite de peticiones por IP."),
("Application Load Balancer","Termina HTTPS, redirige HTTP→HTTPS y reparte entre","2 zonas; saca de servicio al servidor que no responde."),
("Auto Scaling group (EC2)","2 a 4 servidores t3.micro; agrega instancias con CPU > 50 %","y reemplaza las que fallan. Sin SSH (Session Manager)."),
("Amazon ElastiCache (Valkey)","Caché en memoria compartida: resultados de consultas,","bloques HTML de las páginas y sesiones. Cifrado TLS."),
("Amazon RDS PostgreSQL","Base de datos en subred privada, cifrada, con respaldo","automático; solo los servidores web pueden conectarse."),
("Amazon CloudFront","CDN de CSS, JS, fuentes e íconos con nombres con hash","y caché de 1 año en el borde y en el navegador."),
("AWS Backup","Plan de copias diarias de la base de datos en una","bóveda; base del plan de recuperación ante desastres."),
("Amazon CloudWatch + SNS","Métricas y alarmas: servidores no saludables, errores","5xx y CPU de la base de datos; aviso por correo."),
("GitHub","Control de versiones. Cada servidor nuevo clona main al","arrancar; un instance refresh publica una versión."),
("AWS CloudFormation","Toda la infraestructura en una plantilla (código):","se crea, actualiza o reconstruye con un comando."),
]
y=160
for i,(t,l1,l2) in enumerate(pasos,1):
    badge(lx+34,y+10,i)
    a(f'<text x="{lx+58}" y="{y+15}" class="lt1">{t}</text>')
    a(f'<text x="{lx+58}" y="{y+33}" class="lt2">{l1}</text>')
    a(f'<text x="{lx+58}" y="{y+49}" class="lt2">{l2}</text>')
    y+=74
a('</svg>')
svg="\n".join(out)
open("arquitectura_ref.svg","w").write(svg)
open("arquitectura_ref.html","w").write('<!DOCTYPE html><html><head><meta charset="utf-8"><style>@font-face{font-family:Figtree;src:url(../static/vendor/fonts/figtree-latin-wght-normal.woff2)}body{margin:0}</style></head><body>'+svg+'</body></html>')
