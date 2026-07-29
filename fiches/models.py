"""
Modèles Django.

Deux familles de modèles cohabitent volontairement :

1. Les modèles "miroir" (managed = False) qui pointent vers les tables
   SQL Server existantes de l'application métier (Fiche_technique,
   Detaille_Fiche_Technique, Nature_article_Cuisine). Django ne créera
   ni ne modifiera jamais ces tables : elles sont gérées par
   l'application VB/SQL existante. On se contente de les lire/écrire.

2. Les nouveaux modèles "managed = True" créés pour ce stage, qui
   ajoutent la couche nutritionnelle (CIQUAL) sans toucher au schéma
   existant : Aliment_Nutrition (une ligne par article, code = Codart).

Remarque importante sur Detaille_Fiche_Technique :
La clé primaire réelle en base est composite (Code_Fiche, Code_regime,
Codart). Django ne gère pas nativement les clés composites avant la
5.2 (CompositePrimaryKey). Pour rester compatible avec un existant que
l'on ne modifie pas, on déclare Codart comme "primary_key" Django
(obligatoire techniquement), mais on ne s'appuie JAMAIS sur ce pk pour
les mises à jour/suppressions : save()/delete() sont surchargés pour
toujours filtrer sur les 3 colonnes réelles de la clé métier.
"""
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import models


# ==========================================================================
# 1. MODELES MIROIR - Base existante (managed = False)
# ==========================================================================

class NatureArticleCuisine(models.Model):
    """Table [dbo].[Nature_article_Cuisine] - référentiel des articles/ingrédients."""

    code = models.CharField(max_length=20, primary_key=True, db_column='Code')
    designation = models.CharField(max_length=100, null=True, blank=True, db_column='Designation')
    unimes = models.CharField(max_length=10, db_column='unimes')
    taux_chute = models.DecimalField(max_digits=18, decimal_places=3, db_column='Taux_chute', default=0)
    coddep = models.CharField(max_length=2, db_column='CodDep', blank=True, default='')

    class Meta:
        managed = False
        db_table = 'Nature_article_Cuisine'
        verbose_name = 'Article de cuisine'
        verbose_name_plural = 'Articles de cuisine'
        ordering = ['designation']

    def __str__(self):
        return f'{self.code} - {self.designation or ""}'

    @property
    def a_une_fiche_nutritionnelle(self):
        return hasattr(self, 'nutrition')


class FicheTechnique(models.Model):
    """Table [dbo].[Fiche_technique] - le "plat"."""

    code = models.CharField(max_length=10, primary_key=True, db_column='Code')
    designation = models.CharField(max_length=100, db_column='Designation')
    code_composition = models.CharField(max_length=2, db_column='Code_Composition', blank=True, default='')
    nombre_personne = models.DecimalField(max_digits=18, decimal_places=0, db_column='Nombre_Personne')
    version = models.DecimalField(max_digits=18, decimal_places=0, db_column='Version', default=1)
    user_create = models.CharField(max_length=50, db_column='User_Create', blank=True, default='')
    date_creation = models.DateTimeField(db_column='Date_Creation')
    actif = models.BooleanField(db_column='Actif', default=True)
    prix_achat_ht = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True, db_column='Prix_Achat_HT')
    code_prest = models.CharField(max_length=50, null=True, blank=True, db_column='Code_Prest')
    cout_total_fiche = models.DecimalField(max_digits=18, decimal_places=3, db_column='Cout_total_fiche', default=0)
    valider = models.BooleanField(db_column='valider', default=False)
    user_valide = models.CharField(max_length=20, null=True, blank=True, db_column='user_valide')
    date_valide = models.DateTimeField(null=True, blank=True, db_column='date_valide')
    user_devalide = models.CharField(max_length=20, null=True, blank=True, db_column='user_Devalide')
    date_devalide = models.DateTimeField(null=True, blank=True, db_column='date_Devalide')

    class Meta:
        managed = False
        db_table = 'Fiche_technique'
        verbose_name = 'Fiche technique'
        verbose_name_plural = 'Fiches techniques'
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.designation}'

    @property
    def etat_label(self):
        return 'Validée' if self.valider else 'Non validée'

    def regimes(self):
        """Liste des régimes distincts associés à cette fiche."""
        return (
            DetailleFicheTechnique.objects.filter(code_fiche=self.code)
            .values_list('code_regime', flat=True)
            .distinct()
        )


class DetailleFicheTechnique(models.Model):
    """Table [dbo].[Detaille_Fiche_Technique] - lignes d'ingrédients d'une fiche."""

    code_fiche = models.ForeignKey(
        FicheTechnique, on_delete=models.CASCADE, db_column='Code_Fiche',
        related_name='lignes', to_field='code',
    )
    code_regime = models.CharField(max_length=8, db_column='Code_regime')
    # Codart déclaré "primary_key" pour satisfaire Django (voir note en tête
    # de fichier) : NE PAS utiliser comme identifiant fiable d'une ligne.
    codart = models.ForeignKey(
        NatureArticleCuisine, on_delete=models.PROTECT, db_column='Codart',
        related_name='lignes_fiches', to_field='code', primary_key=True,
    )
    unite_grammage = models.CharField(max_length=2, db_column='Unite_Grammage')
    quantite = models.DecimalField(max_digits=18, decimal_places=3, db_column='Quantite')
    prix = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True, db_column='prix')

    class Meta:
        managed = False
        db_table = 'Detaille_Fiche_Technique'
        verbose_name = 'Ligne de fiche technique'
        verbose_name_plural = 'Lignes de fiche technique'
        unique_together = (('code_fiche', 'code_regime', 'codart'),)

    def __str__(self):
        return f'{self.code_fiche_id} / {self.code_regime} / {self.codart_id}'

    # --- Sécurité clé composite : ne jamais faire confiance au pk Django ---
    def save(self, *args, **kwargs):
        is_new = self._state.adding
        if is_new:
            super().save(*args, **kwargs)
        else:
            DetailleFicheTechnique.objects.filter(
                code_fiche_id=self.code_fiche_id,
                code_regime=self.code_regime,
                codart_id=self.codart_id,
            ).update(
                unite_grammage=self.unite_grammage,
                quantite=self.quantite,
                prix=self.prix,
            )

    def delete(self, *args, **kwargs):
        DetailleFicheTechnique.objects.filter(
            code_fiche_id=self.code_fiche_id,
            code_regime=self.code_regime,
            codart_id=self.codart_id,
        ).delete()

    @property
    def quantite_en_grammes(self):
        facteur = settings.UNITES_VERS_GRAMMES.get(self.unite_grammage.upper())
        if facteur is None:
            return None
        return Decimal(self.quantite) * Decimal(facteur)


# ==========================================================================
# 2. NOUVEAUX MODELES - Couche nutritionnelle (managed = True)
#    Ajoutés par ce stage, sans impact sur le schéma existant.
# ==========================================================================

class AlimentNutrition(models.Model):
    """
    Fiche nutritionnelle d'un article, pour 100 g (ou 100 ml).
    Reliée 1-1 à Nature_article_Cuisine via son code.
    Alimentée manuellement ou par import CIQUAL / USDA FoodData Central.
    """

    SOURCE_CHOICES = [
        ('CIQUAL', 'CIQUAL (ANSES)'),
        ('USDA', 'USDA FoodData Central'),
        ('MANUEL', 'Saisie manuelle'),
    ]

    article = models.OneToOneField(
        NatureArticleCuisine, on_delete=models.CASCADE, primary_key=True,
        db_column='codart', related_name='nutrition', to_field='code',
    )
    # Valeurs nutritionnelles pour 100 g / 100 ml
    calories_kcal = models.DecimalField('Calories (kcal/100g)', max_digits=8, decimal_places=2, default=0)
    proteines_g = models.DecimalField('Protéines (g/100g)', max_digits=8, decimal_places=2, default=0)
    lipides_g = models.DecimalField('Lipides (g/100g)', max_digits=8, decimal_places=2, default=0)
    glucides_g = models.DecimalField('Glucides (g/100g)', max_digits=8, decimal_places=2, default=0)
    fibres_g = models.DecimalField('Fibres (g/100g)', max_digits=8, decimal_places=2, null=True, blank=True)
    sodium_mg = models.DecimalField('Sodium (mg/100g)', max_digits=8, decimal_places=2, null=True, blank=True)

    # Nécessaire uniquement pour les articles dont l'unité de grammage
    # dans la fiche est "UN" (une pièce, ex: 1 oeuf, 1 yaourt...).
    poids_unitaire_g = models.DecimalField(
        'Poids moyen d\'une unité (g)', max_digits=8, decimal_places=2,
        null=True, blank=True,
        help_text="Renseigner uniquement si l'article se grammage à l'unité (UN).",
    )

    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='CIQUAL')
    code_ciqual = models.CharField('Code CIQUAL/USDA d\'origine', max_length=20, blank=True, default='')
    date_maj = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'Aliment_Nutrition'
        verbose_name = 'Fiche nutritionnelle'
        verbose_name_plural = 'Fiches nutritionnelles'
        ordering = ['article__designation']

    def __str__(self):
        return f'Nutrition de {self.article_id}'

    def calories_pour(self, grammes: Decimal) -> Decimal:
        return self._valeur_pour(self.calories_kcal, grammes)

    def _valeur_pour(self, valeur_100g, grammes: Decimal) -> Decimal:
        if valeur_100g is None or grammes is None:
            return Decimal('0')
        resultat = (Decimal(valeur_100g) * Decimal(grammes)) / Decimal('100')
        return resultat.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
