import math
S=38; C=math.cos(math.radians(30)); N=0.5
OX,OY=560,170
W,D=27,18
def P(x,y,z=0): return (OX+(x-y)*C*S, OY+(x+y)*N*S - z*S)
def pts(l): return " ".join(f"{a:.1f},{b:.1f}" for a,b in l)
out=[]
def a(s): out.append(s)
def poly(l,fill,stroke="#4a5560",sw=1.2,extra=""): a(f'<polygon points="{pts(l)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>')
def plane_text(x,y,z,txt,size=0.42,color="#fff",weight=800,axis="x",anchor="middle"):
    X,Y=P(x,y,z)
    if axis=="x": m=f"matrix({C},{N},{-C},{N},{X:.1f},{Y:.1f})"
    else: m=f"matrix({C},{-N},{C},{N},{X:.1f},{Y:.1f})"
    a(f'<text transform="{m}" font-size="{size*S:.1f}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}" dominant-baseline="middle">{txt}</text>')
def box(x,y,w,d,h,top="#f5f7f9",left="#c3ccd5",right="#dde3e9",dashed=False,label=None,lcolor="#1f6fb2",lw=None):
    da='stroke-dasharray="5 4"' if dashed else ""
    op=' fill-opacity="0.55"' if dashed else ""
    # faces visible: top, left (y+d side), right (x+w side)
    poly([P(x,y+d,0),P(x+w,y+d,0),P(x+w,y+d,h),P(x,y+d,h)],left,extra=da+op)
    poly([P(x+w,y,0),P(x+w,y+d,0),P(x+w,y+d,h),P(x+w,y,h)],right,extra=da+op)
    poly([P(x,y,h),P(x+w,y,h),P(x+w,y+d,h),P(x,y+d,h)],top,extra=da+op)
    if label:
        lw_=lw or min(w*0.8,0.55*len(label)*0.42+0.4)
        cx,cy=x+w/2,y+d/2
        poly([P(cx-lw_/2,cy-0.28,h),P(cx+lw_/2,cy-0.28,h),P(cx+lw_/2,cy+0.28,h),P(cx-lw_/2,cy+0.28,h)],lcolor,stroke="none",extra=('fill-opacity="0.6"' if dashed else ""))
        plane_text(cx,cy,h,label,size=0.34)
def cyl(x,y,r,h,top="#f3e8f9",side="#d8bde6",label=None,dashed=False,lcolor="#8a3fb0"):
    da='stroke-dasharray="5 4"' if dashed else ""
    op=' fill-opacity="0.55"' if dashed else ""
    X,Y=P(x,y,0); rx=r*S*1.22; ry=rx*0.58
    Xt,Yt=P(x,y,h)
    a(f'<path d="M{X-rx:.1f},{Y:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {X+rx:.1f},{Y:.1f} L{Xt+rx:.1f},{Yt:.1f} L{Xt-rx:.1f},{Yt:.1f} Z" fill="{side}" stroke="#4a5560" stroke-width="1.2" {da}{op}/>')
    a(f'<ellipse cx="{Xt:.1f}" cy="{Yt:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{top}" stroke="#4a5560" stroke-width="1.2" {da}{op}/>')
    if label:
        a(f'<text x="{Xt:.1f}" y="{Yt+5:.1f}" text-anchor="middle" font-size="15" font-weight="800" fill="{lcolor}">{label}</text>')
def line(path,dashed=False,color="#3a4650",w=1.6,arrow=True):
    l=[P(*p) for p in path]
    d="M"+" L".join(f"{u:.1f},{v:.1f}" for u,v in l)
    da=' stroke-dasharray="6 5"' if dashed else ''
    mk=' marker-end="url(#ar)"' if arrow else ''
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}"{da}{mk}/>')
def label(x,y,z,txt,color="#e07b00",size=17,sub=None,anchor="middle",dx=0,dy=0):
    X,Y=P(x,y,z); X+=dx; Y+=dy
    a(f'<text x="{X:.1f}" y="{Y:.1f}" text-anchor="{anchor}" font-size="{size}" font-weight="800" fill="{color}">{txt}</text>')
    if sub: a(f'<text x="{X:.1f}" y="{Y+16:.1f}" text-anchor="{anchor}" font-size="12.5" font-weight="600" fill="#5a6670">{sub}</text>')
def num(x,y,z,n,dx=0,dy=0):
    X,Y=P(x,y,z); X+=dx; Y+=dy
    a(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="12" fill="#232F3E" stroke="#fff" stroke-width="2"/><text x="{X:.1f}" y="{Y+4.5:.1f}" text-anchor="middle" font-size="13" font-weight="800" fill="#fff">{n}</text>')
def band(x0,x1,yc,wid=1.7,color="#f0a51e",txt=None):
    h=wid/2; t=0.9
    l=[(x0+t,yc-h),(x1-t,yc-h),(x1-t,yc-h-0.45),(x1,yc),(x1-t,yc+h+0.45),(x1-t,yc+h),(x0+t,yc+h),(x0+t,yc+h+0.45),(x0,yc),(x0+t,yc-h-0.45)]
    poly([P(u,v,0.02) for u,v in l],color,stroke="none",extra='fill-opacity="0.9"')

H=1080; Wd=1760
a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd}" height="{H}" viewBox="0 0 {Wd} {H}">')
a('<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0L10,5L0,10z" fill="#3a4650"/></marker><style>text{font-family:Figtree,Inter,Arial,sans-serif}</style></defs>')
a('<rect width="100%" height="100%" fill="#fff"/>')
poly([P(0,0),P(W,0),P(W,D),P(0,D)],"#ffffff",stroke="#c4ccd3",sw=1.5)
for i in range(1,W): a(f'<line x1="{P(i,0)[0]:.1f}" y1="{P(i,0)[1]:.1f}" x2="{P(i,D)[0]:.1f}" y2="{P(i,D)[1]:.1f}" stroke="#e6eaee" stroke-width="1"/>')
for j in range(1,D): a(f'<line x1="{P(0,j)[0]:.1f}" y1="{P(0,j)[1]:.1f}" x2="{P(W,j)[0]:.1f}" y2="{P(W,j)[1]:.1f}" stroke="#e6eaee" stroke-width="1"/>')
# VPC y bandas
poly([P(8.6,2.6,0.01),P(26.2,2.6,0.01),P(26.2,12.9,0.01),P(8.6,12.9,0.01)],"#8C4FFF",stroke="#8C4FFF",sw=1.6,extra='fill-opacity="0.035" stroke-dasharray="8 6"')
plane_text(9.0,13.45,0.01,"VPC 10.20.0.0/16 · región us-east-2 (Ohio)",size=0.4,color="#7a3ff0",anchor="start")
band(9.4,25.8,5.0); band(9.4,25.8,10.6)
plane_text(19.0,6.55,0.02,"Zona de disponibilidad A",size=0.42,color="#b86400",anchor="start")
plane_text(19.0,12.15,0.02,"Zona de disponibilidad B",size=0.42,color="#b86400",anchor="start")
# líneas sobre el piso
line([(2.9,13.1),(2.9,14.9)])
line([(2.5,12.0),(2.5,9.7)])
line([(3.6,12.2),(7.1,12.2),(7.1,9.5)])
line([(3.4,7.0),(5.9,7.0)],dashed=True)
line([(6.6,6.2),(6.6,5.0),(10.4,5.0)])
line([(8.4,7.6),(9.0,7.6),(9.0,10.6),(10.4,10.6)])
line([(12.2,4.6),(16.4,4.6)])
line([(12.2,10.0),(15.2,10.0),(15.2,5.6),(16.4,5.6)])
line([(11.3,3.9),(11.3,3.3),(21.5,3.3),(21.5,3.9)])
line([(12.2,11.6),(19.9,11.6),(19.9,5.6),(20.4,5.6)])
line([(21.5,6.2),(21.5,9.3)],dashed=True)
line([(23.9,2.4),(23.9,5.0),(22.7,5.0)],dashed=True)
# etiquetas sobre el piso (estilo arquitectura isométrica)
fl=lambda x,y,t,c="#e07b00",sz=0.4: plane_text(x,y,0.02,t,size=sz,color=c,anchor="start")
fl(1.4,17.2,"Route 53 · DNS",c="#7a3ff0")
fl(0.6,10.2,"CloudFront · CDN",c="#7a3ff0")
fl(5.6,10.4,"WAF + certificado ACM",c="#c9283f",sz=0.36)
fl(10.4,6.55,"EC2 t3.micro",c="#c45f00",sz=0.36)
fl(10.4,12.15,"EC2 t3.micro",c="#c45f00",sz=0.36)
fl(16.3,6.55,"ElastiCache",c="#a01fa8",sz=0.36)
fl(16.3,12.15,"réplica (opcional)",c="#a07ab0",sz=0.32)
fl(20.3,7.0,"RDS primaria",c="#1f5fa8",sz=0.36)
fl(20.3,12.4,"RDS en espera",c="#1f5fa8",sz=0.36)
fl(21.6,8.0,"replicación",c="#6b7680",sz=0.3)
# objetos (de atrás hacia adelante)
objs=[]
def B(*args,**kw): objs.append(((args[0]+args[2]/2)+(args[1]+args[3]/2),lambda: box(*args,**kw)))
def Cy(x,y,*args,**kw): objs.append((x+y,lambda: cyl(x,y,*args,**kw)))
B(10.9,0.8,1.5,1.5,1.0,top="#eceff2",left="#9aa5af",right="#c9d0d6",label="GIT",lcolor="#232F3E")
B(14.8,0.8,1.5,1.5,1.0,top="#fde7f1",left="#ef93bd",right="#f6c1da",label="CFN",lcolor="#E7157B")
B(18.8,0.8,1.5,1.5,1.0,top="#fde7f1",left="#ef93bd",right="#f6c1da",label="CW",lcolor="#E7157B")
B(22.7,0.8,1.5,1.5,1.0,top="#eef6e2",left="#a8cf6e",right="#cfe5ae",label="BK",lcolor="#7AA116")
B(1.6,7.9,1.8,1.8,1.4,label="CF",lcolor="#8C4FFF")
B(5.9,6.2,2.5,1.8,1.0,label="ALB",lcolor="#8C4FFF")
B(6.2,8.8,1.8,0.6,1.3,top="#fbe3e6",left="#e8a7b0",right="#f2c7cd",label="WAF",lcolor="#DD344C",lw=1.1)
B(10.5,4.0,1.6,1.6,1.1,top="#fff4e5",left="#f0b56b",right="#f7d3a3",label="t3",lcolor="#ED7100")
B(13.0,4.1,1.4,1.4,1.0,top="#fff4e5",left="#f0b56b",right="#f7d3a3",label="t3",lcolor="#ED7100",dashed=True)
B(10.5,9.6,1.6,1.6,1.1,top="#fff4e5",left="#f0b56b",right="#f7d3a3",label="t3",lcolor="#ED7100")
B(13.0,9.7,1.4,1.4,1.0,top="#fff4e5",left="#f0b56b",right="#f7d3a3",label="t3",lcolor="#ED7100",dashed=True)
B(16.5,4.0,1.8,1.8,1.3,top="#f6e8fb",left="#cf9fe3",right="#e6c9f1",label="VK",lcolor="#C925D1")
B(16.5,9.6,1.8,1.8,1.3,top="#f6e8fb",left="#cf9fe3",right="#e6c9f1",label="VK",lcolor="#C925D1",dashed=True)
Cy(21.5,5.0,0.95,1.6,label="P")
Cy(21.5,10.6,0.95,1.6,label="S",dashed=True)
B(1.8,15.0,1.8,1.8,1.0,label="R53",lcolor="#8C4FFF")
objs.sort(key=lambda o:o[0])
for _,f in objs: f()
# usuario
X,Y=P(2.9,12.5,0)
a(f'<ellipse cx="{X:.1f}" cy="{Y:.1f}" rx="26" ry="11" fill="#e8ecef"/><circle cx="{X:.1f}" cy="{Y-50:.1f}" r="13" fill="#1d252c"/><path d="M{X-20:.1f},{Y-4:.1f} Q{X-20:.1f},{Y-36:.1f} {X:.1f},{Y-36:.1f} Q{X+20:.1f},{Y-36:.1f} {X+20:.1f},{Y-4:.1f} Z" fill="#1d252c"/>')
a(f'<text x="{X+30:.1f}" y="{Y-20:.1f}" text-anchor="start" font-size="16" font-weight="800" fill="#232F3E">Usuarios</text>')
# números sobre cada servicio
for (x,y,z,n) in [(2.7,15.9,1.0,1),(7.6,9.1,1.3,2),(6.3,9.1,1.3,3),(7.1,7.1,1.0,4),(10.0,7.95,0,5),(17.4,4.9,1.3,6),(21.5,5.0,1.6,7),(2.5,8.8,1.4,8),(23.45,1.55,1.0,9),(19.55,1.55,1.0,10),(11.65,1.55,1.0,11),(15.55,1.55,1.0,12)]:
    num(x,y,z,n,dy=-30)
plane_text(10.2,7.95,0.02,"Auto Scaling · 2 a 4",size=0.5,color="#2453a6",anchor="start")
for (x,y,t,c) in [(11.65,1.55,"GitHub","#232F3E"),(15.55,1.55,"CloudFormation","#c2126a"),(19.55,1.55,"CloudWatch","#c2126a"),(23.45,1.55,"AWS Backup","#5f8a10")]:
    X,Y=P(x,y,1.0); a(f'<text x="{X+16:.1f}" y="{Y-25:.1f}" font-size="14.5" font-weight="800" fill="{c}">{t}</text>')
# título
a('<text x="40" y="58" font-size="30" font-weight="800" fill="#0f4c3a">Huella Verde SV en AWS</text>')
a('<text x="40" y="88" font-size="16" fill="#545b64">Vista isométrica de la arquitectura: dos zonas de disponibilidad, autoescalado, caché en memoria y base de datos en subred privada.</text>')
# leyenda abajo a la derecha
lx,ly=1290,770
items=["1 Route 53 · DNS","2 ACM · certificado HTTPS","3 WAF · firewall de aplicaciones","4 Balanceador en 2 zonas","5 Auto Scaling · 2 a 4 EC2","6 ElastiCache · memoria compartida","7 RDS PostgreSQL","8 CloudFront · CDN","9 AWS Backup","10 CloudWatch · alarmas","11 GitHub · versiones","12 CloudFormation · IaC"]
a(f'<rect x="{lx-18}" y="{ly-30}" width="460" height="{len(items)*22+46}" rx="10" fill="#f6f8fa" stroke="#d5dbe1"/>')
a(f'<text x="{lx}" y="{ly-6}" font-size="15" font-weight="800" fill="#16191f">Servicios</text>')
for i,t in enumerate(items):
    n,rest=t.split(" ",1)
    yy=ly+18+i*22
    a(f'<circle cx="{lx+10}" cy="{yy-5}" r="9" fill="#232F3E"/><text x="{lx+10}" y="{yy-1}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#fff">{n}</text><text x="{lx+28}" y="{yy}" font-size="13.5" fill="#2b333b">{rest}</text>')
a('</svg>')
open('iso.svg','w').write("\n".join(out))
open('iso.html','w').write('<!DOCTYPE html><html><head><meta charset="utf-8"><style>@font-face{font-family:Figtree;src:url(../static/vendor/fonts/figtree-latin-wght-normal.woff2)}body{margin:0}</style></head><body>'+"\n".join(out)+'</body></html>')
