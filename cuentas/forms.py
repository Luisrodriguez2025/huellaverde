from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Rol, Universidad, Usuario


class RegistroVoluntarioForm(UserCreationForm):
    first_name = forms.CharField(label="Nombres", max_length=150)
    last_name = forms.CharField(label="Apellidos", max_length=150)
    email = forms.EmailField(label="Correo electrónico")
    universidad = forms.ModelChoiceField(
        queryset=Universidad.objects.filter(verificada=True), required=False, empty_label="Elige tu universidad"
    )
    carnet = forms.CharField(label="Carné estudiantil", max_length=30, required=False)

    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("username", "first_name", "last_name", "email", "universidad", "carnet")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            campo.widget.attrs["class"] = "form-select" if nombre == "universidad" else "form-control"
        # En la lista se ve el nombre completo y las siglas: "Universidad Don Bosco (UDB)".
        self.fields["universidad"].label_from_instance = lambda u: f"{u.nombre} ({u.siglas})"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.rol = Rol.VOLUNTARIO
        if commit:
            user.save()
        return user


class CodigoMFAForm(forms.Form):
    codigo = forms.CharField(
        label="Código de 6 dígitos",
        max_length=7,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code", "autofocus": True}),
    )
