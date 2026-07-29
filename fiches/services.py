"""
Couche de service : calcul nutritionnel des fiches techniques.

Principe (voir cahier des charges du stage) :
    Pour chaque ligne d'une fiche technique (ingrédient + quantité),
    on récupère la fiche nutritionnelle CIQUAL de l'article (valeurs
    pour 100 g), on convertit la quantité utilisée en grammes, puis :

        valeur_ingredient = valeur_pour_100g * grammes_utilises / 100

    Le total de la recette est la somme sur toutes les lignes, et la
    valeur par personne est le total divisé par Nombre_Personne.
"""
from dataclasses import dataclass, field
from decimal import Decimal

from django.conf import settings

from .models import DetailleFicheTechnique, FicheTechnique


@dataclass
class LigneNutritionResult:
    codart: str
    designation: str
    quantite: Decimal
    unite: str
    grammes: Decimal | None
    calories: Decimal = Decimal('0')
    proteines: Decimal = Decimal('0')
    lipides: Decimal = Decimal('0')
    glucides: Decimal = Decimal('0')
    fibres: Decimal = Decimal('0')
    sodium: Decimal = Decimal('0')
    avertissement: str = ''


@dataclass
class NutritionFicheResult:
    calories: Decimal = Decimal('0')
    proteines: Decimal = Decimal('0')
    lipides: Decimal = Decimal('0')
    glucides: Decimal = Decimal('0')
    fibres: Decimal = Decimal('0')
    sodium: Decimal = Decimal('0')
    calories_par_personne: Decimal = Decimal('0')
    proteines_par_personne: Decimal = Decimal('0')
    lipides_par_personne: Decimal = Decimal('0')
    glucides_par_personne: Decimal = Decimal('0')
    fibres_par_personne: Decimal = Decimal('0')
    lignes: list = field(default_factory=list)
    ingredients_sans_donnees: list = field(default_factory=list)

    def as_dict_par_personne(self):
        return {
            'calories': self.calories_par_personne,
            'proteines': self.proteines_par_personne,
            'lipides': self.lipides_par_personne,
            'glucides': self.glucides_par_personne,
            'fibres': self.fibres_par_personne,
        }


def convertir_en_grammes(quantite: Decimal, unite: str, poids_unitaire_g=None):
    """Convertit une quantité (unité de la fiche) en grammes.

    Retourne None si la conversion est impossible (ex: unité 'UN' sans
    poids unitaire renseigné dans la fiche nutritionnelle de l'article).
    """
    unite = (unite or '').upper()
    if unite == 'UN':
        if poids_unitaire_g:
            return Decimal(quantite) * Decimal(poids_unitaire_g)
        return None
    facteur = settings.UNITES_VERS_GRAMMES.get(unite)
    if facteur is None:
        return None
    return Decimal(quantite) * Decimal(facteur)


def calculer_nutrition_fiche(fiche: FicheTechnique, code_regime: str) -> NutritionFicheResult:
    """Calcule les valeurs nutritionnelles totales et par personne d'une
    fiche technique, pour un régime donné.
    """
    resultat = NutritionFicheResult()
    nb_personnes = Decimal(fiche.nombre_personne) if fiche.nombre_personne else Decimal('1')

    lignes = (
        DetailleFicheTechnique.objects.filter(code_fiche=fiche, code_regime=code_regime)
        .select_related('codart', 'codart__nutrition')
    )

    for ligne in lignes:
        article = ligne.codart
        nutrition = getattr(article, 'nutrition', None)

        ligne_result = LigneNutritionResult(
            codart=article.code,
            designation=article.designation or article.code,
            quantite=ligne.quantite,
            unite=ligne.unite_grammage,
            grammes=None,
        )

        if nutrition is None:
            ligne_result.avertissement = "Aucune fiche nutritionnelle CIQUAL associée"
            resultat.ingredients_sans_donnees.append(article.code)
            resultat.lignes.append(ligne_result)
            continue

        grammes = convertir_en_grammes(ligne.quantite, ligne.unite_grammage, nutrition.poids_unitaire_g)
        ligne_result.grammes = grammes

        if grammes is None:
            ligne_result.avertissement = (
                f"Unité '{ligne.unite_grammage}' non convertible en grammes "
                "(poids unitaire manquant)"
            )
            resultat.ingredients_sans_donnees.append(article.code)
            resultat.lignes.append(ligne_result)
            continue

        ligne_result.calories = nutrition._valeur_pour(nutrition.calories_kcal, grammes)
        ligne_result.proteines = nutrition._valeur_pour(nutrition.proteines_g, grammes)
        ligne_result.lipides = nutrition._valeur_pour(nutrition.lipides_g, grammes)
        ligne_result.glucides = nutrition._valeur_pour(nutrition.glucides_g, grammes)
        ligne_result.fibres = nutrition._valeur_pour(nutrition.fibres_g, grammes) if nutrition.fibres_g else Decimal('0')
        ligne_result.sodium = nutrition._valeur_pour(nutrition.sodium_mg, grammes) if nutrition.sodium_mg else Decimal('0')

        resultat.calories += ligne_result.calories
        resultat.proteines += ligne_result.proteines
        resultat.lipides += ligne_result.lipides
        resultat.glucides += ligne_result.glucides
        resultat.fibres += ligne_result.fibres
        resultat.sodium += ligne_result.sodium

        resultat.lignes.append(ligne_result)

    if nb_personnes:
        resultat.calories_par_personne = (resultat.calories / nb_personnes).quantize(Decimal('0.01'))
        resultat.proteines_par_personne = (resultat.proteines / nb_personnes).quantize(Decimal('0.01'))
        resultat.lipides_par_personne = (resultat.lipides / nb_personnes).quantize(Decimal('0.01'))
        resultat.glucides_par_personne = (resultat.glucides / nb_personnes).quantize(Decimal('0.01'))
        resultat.fibres_par_personne = (resultat.fibres / nb_personnes).quantize(Decimal('0.01'))

    return resultat
