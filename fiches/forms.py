from django import forms

from .models import AlimentNutrition, DetailleFicheTechnique, FicheTechnique, NatureArticleCuisine


class AlimentNutritionForm(forms.ModelForm):
    class Meta:
        model = AlimentNutrition
        fields = [
            'article', 'calories_kcal', 'proteines_g', 'lipides_g',
            'glucides_g', 'fibres_g', 'sodium_mg', 'poids_unitaire_g',
            'source', 'code_ciqual',
        ]
        widgets = {
            'article': forms.Select(attrs={'class': 'form-select'}),
            'calories_kcal': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'proteines_g': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'lipides_g': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'glucides_g': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'fibres_g': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'sodium_mg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'poids_unitaire_g': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'source': forms.Select(attrs={'class': 'form-select'}),
            'code_ciqual': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ne proposer que les articles qui n'ont pas encore de fiche
        # nutritionnelle, sauf en édition (on garde l'article courant).
        qs = NatureArticleCuisine.objects.all()
        if self.instance and self.instance.pk:
            self.fields['article'].disabled = True
        else:
            qs = qs.filter(nutrition__isnull=True)
        self.fields['article'].queryset = qs


class FicheFiltreForm(forms.Form):
    ETAT_CHOICES = [
        ('tous', 'Tous'),
        ('valide', 'Validée'),
        ('non_valide', 'Non validée'),
    ]
    ACTIF_CHOICES = [
        ('tous', 'Tous'),
        ('actif', 'Actif'),
        ('non_actif', 'Non actif'),
    ]
    q = forms.CharField(required=False, label='Recherche (code ou désignation)')
    etat = forms.ChoiceField(choices=ETAT_CHOICES, required=False, initial='tous')
    actif = forms.ChoiceField(choices=ACTIF_CHOICES, required=False, initial='tous')


class FicheTechniqueForm(forms.ModelForm):
    """Création d'une nouvelle fiche technique (repas).

    On ne demande que les champs indispensables : les autres colonnes de
    la table existante (version, cout, validation...) sont initialisées
    à des valeurs par défaut sûres dans la vue.
    """

    class Meta:
        model = FicheTechnique
        fields = ['code', 'designation', 'nombre_personne', 'actif']
        widgets = {
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ex: FT000200', 'maxlength': 10}),
            'designation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ex: TAJINE DE POULET'}),
            'nombre_personne': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'step': 1}),
            'actif': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_code(self):
        code = self.cleaned_data['code'].strip().upper()
        if FicheTechnique.objects.filter(code=code).exists():
            raise forms.ValidationError("Ce code de fiche existe déjà.")
        return code