
# boutique/forms.py
from django import forms
from .models import Client, Commande

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['nom', 'prenom', 'email', 'telephone', 'adresse', 'code_postal', 'ville']
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 3}),
        }

class CommandeForm(forms.Form):
    adresse_livraison = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}))
    notes = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)
    date_livraison_souhaitee = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=False
    )
