from django import forms

from .models import Actividad, ResultadoImpacto


class ActividadForm(forms.ModelForm):
    class Meta:
        model = Actividad
        fields = [
            "titulo", "tipo", "descripcion", "inicio", "fin", "lugar", "departamento",
            "latitud", "longitud", "radio_metros", "cupo", "horas",
        ]
        widgets = {
            "inicio": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "fin": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "descripcion": forms.Textarea(attrs={"rows": 4}),
            "latitud": forms.NumberInput(attrs={"step": "any"}),
            "longitud": forms.NumberInput(attrs={"step": "any"}),
        }
        help_texts = {"latitud": "Haz clic en el mapa para llenar latitud y longitud."}

    def clean(self):
        datos = super().clean()
        if datos.get("inicio") and datos.get("fin") and datos["fin"] <= datos["inicio"]:
            self.add_error("fin", "La hora de fin debe ser posterior al inicio.")
        lat, lng = datos.get("latitud"), datos.get("longitud")
        # Caja aproximada de El Salvador
        if lat is not None and lng is not None and not (13.0 <= lat <= 14.5 and -90.2 <= lng <= -87.6):
            self.add_error("latitud", "La ubicación debe estar dentro de El Salvador.")
        return datos


class ResultadoForm(forms.ModelForm):
    class Meta:
        model = ResultadoImpacto
        fields = ["basura_kg", "reciclable_kg", "arboles", "metros_limpios", "notas"]
        widgets = {"notas": forms.Textarea(attrs={"rows": 2})}
