"""Genera el certificado PDF de horas sociales con su código de verificación."""
import io

import qrcode
from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

VERDE = colors.HexColor("#1f6f4a")
GRIS = colors.HexColor("#4a5560")


def generar_pdf(certificado):
    ins = certificado.inscripcion
    act = ins.actividad
    vol = ins.voluntario
    url = settings.SITE_URL + certificado.get_absolute_url()

    buf = io.BytesIO()
    w, h = landscape(letter)
    c = canvas.Canvas(buf, pagesize=(w, h))
    c.setTitle(f"Certificado {certificado.codigo}")

    c.setStrokeColor(VERDE)
    c.setLineWidth(4)
    c.rect(28, 28, w - 56, h - 56)
    c.setLineWidth(1)
    c.rect(38, 38, w - 76, h - 76)

    c.setFillColor(VERDE)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(w / 2, h - 85, "HUELLA VERDE SV")
    c.setFont("Helvetica", 11)
    c.setFillColor(GRIS)
    c.drawCentredString(w / 2, h - 102, "Plataforma de voluntariado ambiental con horas sociales verificables")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(w / 2, h - 160, "Certificado de horas sociales")

    c.setFont("Helvetica", 13)
    c.drawCentredString(w / 2, h - 200, "Se hace constar que")
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(w / 2, h - 235, vol.get_full_name() or vol.username)
    c.setFont("Helvetica", 12)
    detalle = []
    if vol.carnet:
        detalle.append(f"Carné {vol.carnet}")
    if vol.universidad:
        detalle.append(vol.universidad.nombre)
    if detalle:
        c.drawCentredString(w / 2, h - 255, " · ".join(detalle))

    c.setFont("Helvetica", 13)
    c.drawCentredString(
        w / 2,
        h - 290,
        f"completó {ins.horas_validadas} horas de servicio social en la actividad",
    )
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(w / 2, h - 312, f"«{act.titulo}»")
    c.setFont("Helvetica", 12)
    fecha = timezone.localtime(act.inicio).strftime("%d/%m/%Y")
    c.drawCentredString(w / 2, h - 332, f"organizada por {act.organizacion.nombre} · {act.lugar} · {fecha}")
    c.setFillColor(VERDE)
    c.drawCentredString(w / 2, h - 352, f"Contribución: {act.ods}")

    # Bloque de verificación
    qr = qrcode.make(url, box_size=6, border=1)
    qbuf = io.BytesIO()
    qr.save(qbuf, format="PNG")
    qbuf.seek(0)
    c.drawImage(ImageReader(qbuf), 70, 60, width=95, height=95)
    c.setFillColor(GRIS)
    c.setFont("Helvetica", 9)
    c.drawString(175, 128, "Asistencia registrada con QR rotativo y geolocalización,")
    c.drawString(175, 116, "validada por la ONG organizadora.")
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(colors.black)
    c.drawString(175, 96, f"Código de verificación: {certificado.codigo}")
    c.setFont("Helvetica", 9)
    c.drawString(175, 82, f"Verifique su autenticidad en {settings.SITE_URL}/verificar/")
    emitido = timezone.localtime(certificado.emitido).strftime("%d/%m/%Y %H:%M")
    c.drawString(175, 70, f"Emitido: {emitido}")

    c.showPage()
    c.save()
    return buf.getvalue()
