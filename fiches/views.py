import csv
import io

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, UpdateView

from .forms import AlimentNutritionForm, FicheFiltreForm, FicheTechniqueForm
from .models import (
    AlimentNutrition,
    DetailleFicheTechnique,
    FicheTechnique,
    NatureArticleCuisine,
)
from .services import calculer_nutrition_fiche


# --------------------------------------------------------------------------
# FICHES TECHNIQUES
# --------------------------------------------------------------------------

class FicheListView(ListView):
    """Liste des fiches techniques avec filtres et recherche."""

    model = FicheTechnique
    template_name = 'fiches/fiche_list.html'
    context_object_name = 'fiches'
    paginate_by = 25

    def get_queryset(self):
        qs = FicheTechnique.objects.all()

        form = FicheFiltreForm(self.request.GET or None)

        if form.is_valid():
            q = form.cleaned_data.get('q')
            etat = form.cleaned_data.get('etat')
            actif = form.cleaned_data.get('actif')

            if q:
                qs = qs.filter(
                    Q(code__icontains=q) |
                    Q(designation__icontains=q)
                )

            if etat == 'valide':
                qs = qs.filter(valider=True)

            elif etat == 'non_valide':
                qs = qs.filter(valider=False)

            if actif == 'actif':
                qs = qs.filter(actif=True)

            elif actif == 'non_actif':
                qs = qs.filter(actif=False)

        # Tri par date de creation (plus recent en premier) : une fiche
        # tout juste ajoutee reste toujours visible en haut de la page 1,
        # meme si son code la placerait tres loin en tri alphabetique/numerique.
        return qs.order_by('-date_creation', '-code')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtre_form'] = FicheFiltreForm(self.request.GET or None)
        return ctx


def fiche_create(request):
    """Créer une nouvelle fiche technique (repas)."""

    if request.method == 'POST':
        form = FicheTechniqueForm(request.POST)
        if form.is_valid():
            fiche = form.save(commit=False)
            # Valeurs par defaut sures pour les colonnes non demandees
            # a l'utilisateur (table existante, gerees ailleurs par le
            # logiciel metier historique).
            fiche.date_creation = timezone.now()
            fiche.version = 1
            fiche.cout_total_fiche = 0
            fiche.valider = False
            fiche.code_composition = fiche.code_composition or ''
            fiche.user_create = request.user.username if request.user.is_authenticated else ''
            fiche.save()

            messages.success(request, f"Fiche technique {fiche.code} créée.")
            return redirect('fiches:fiche_detail', code=fiche.code)
    else:
        form = FicheTechniqueForm()

    return render(request, 'fiches/fiche_form.html', {'form': form})


@require_POST
def fiche_delete(request, code):
    """Supprimer une fiche technique et ses lignes d'ingredients associees."""

    fiche = get_object_or_404(FicheTechnique, code=code)

    # Supprime d'abord les lignes d'ingredients (cle composite, pas de
    # veritable contrainte FK garantie cote SQL Server sur du managed=False).
    DetailleFicheTechnique.objects.filter(code_fiche=fiche).delete()
    designation = fiche.designation
    fiche.delete()

    messages.success(request, f"Fiche technique {code} ({designation}) supprimée.")
    return redirect('fiches:fiche_list')


@require_POST
def fiche_valider(request, code):
    """Passe une fiche technique à l'état 'Validée'."""

    fiche = get_object_or_404(FicheTechnique, code=code)

    fiche.valider = True
    fiche.user_valide = request.user.username if request.user.is_authenticated else ''
    fiche.date_valide = timezone.now()
    fiche.save(update_fields=['valider', 'user_valide', 'date_valide'])

    messages.success(request, f"Fiche {code} validée.")
    return redirect(request.META.get('HTTP_REFERER') or 'fiches:fiche_list')


@require_POST
def fiche_devalider(request, code):
    """Repasse une fiche technique à l'état 'Non validée'."""

    fiche = get_object_or_404(FicheTechnique, code=code)

    fiche.valider = False
    fiche.user_devalide = request.user.username if request.user.is_authenticated else ''
    fiche.date_devalide = timezone.now()
    fiche.save(update_fields=['valider', 'user_devalide', 'date_devalide'])

    messages.success(request, f"Fiche {code} repassée en 'Non validée'.")
    return redirect(request.META.get('HTTP_REFERER') or 'fiches:fiche_list')


def FicheDetailView(request, code, code_regime=None):
    """Affiche le détail d'une fiche technique et son bilan nutritionnel."""

    fiche = get_object_or_404(FicheTechnique, code=code)

    regimes_disponibles = list(fiche.regimes())

    if code_regime is None:
        code_regime = (
            regimes_disponibles[0]
            if regimes_disponibles
            else None
        )

    nutrition = None
    lignes = []
    cout_par_personne = None

    if code_regime:
        lignes = list(
            DetailleFicheTechnique.objects.filter(
                code_fiche=fiche,
                code_regime=code_regime
            )
            .select_related(
                'codart',
                'codart__nutrition'
            )
            .order_by('codart__designation')
        )

        nutrition = calculer_nutrition_fiche(
            fiche,
            code_regime
        )

        # On relie chaque ligne "brute" (modifiable : quantite, prix, unite)
        # a son detail nutritionnel calcule (proteines, lipides, glucides,
        # fibres, sodium) pour pouvoir tout afficher sur la meme ligne du
        # tableau, y compris au clic sur l'ingredient.
        nutrition_par_codart = {n.codart: n for n in nutrition.lignes}
        for ligne in lignes:
            ligne.nutri = nutrition_par_codart.get(ligne.codart_id)

        if fiche.nombre_personne:
            cout_par_personne = (
                fiche.cout_total_fiche /
                fiche.nombre_personne
            )

    context = {
        'fiche': fiche,
        'lignes': lignes,
        'nutrition': nutrition,
        'code_regime': code_regime,
        'regimes_disponibles': regimes_disponibles,
        'cout_par_personne': cout_par_personne,
        'articles_disponibles': NatureArticleCuisine.objects.all().order_by('designation'),
    }

    return render(
        request,
        'fiches/fiche_detail.html',
        context
    )


def fiche_pdf(request, code, code_regime):
    """Export PDF de la fiche technique + bilan nutritionnel."""

    fiche = get_object_or_404(
        FicheTechnique,
        code=code
    )

    lignes = list(
        DetailleFicheTechnique.objects.filter(
            code_fiche=fiche,
            code_regime=code_regime
        )
        .select_related(
            'codart',
            'codart__nutrition'
        )
        .order_by('codart__designation')
    )

    nutrition = calculer_nutrition_fiche(
        fiche,
        code_regime
    )

    html = render(
        request,
        'fiches/fiche_pdf.html',
        {
            'fiche': fiche,
            'lignes': lignes,
            'nutrition': nutrition,
            'code_regime': code_regime,
        }
    ).content.decode('utf-8')

    try:
        from xhtml2pdf import pisa
    except ImportError:
        return HttpResponse(
            "Le module 'xhtml2pdf' n'est pas installé "
            "(voir requirements.txt).",
            status=500,
        )

    buffer = io.BytesIO()

    pisa.CreatePDF(
        src=html,
        dest=buffer
    )

    buffer.seek(0)

    response = HttpResponse(
        buffer.read(),
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; '
        f'filename="fiche_{fiche.code}_{code_regime}.pdf"'
    )

    return response


# --------------------------------------------------------------------------
# MODIFICATION DES LIGNES D'UNE FICHE
# --------------------------------------------------------------------------

@require_POST
def ligne_update(request, code, code_regime, codart):
    """Modifier la quantité et l'unité d'un ingrédient."""

    ligne = get_object_or_404(
        DetailleFicheTechnique,
        code_fiche_id=code,
        code_regime=code_regime,
        codart_id=codart,
    )

    try:
        nouvelle_quantite = float(request.POST.get('quantite'))
        if nouvelle_quantite <= 0:
            raise ValueError
    except (TypeError, ValueError):
        messages.error(request, "Quantité invalide : entrez un nombre supérieur à 0.")
        return redirect('fiches:fiche_detail', code=code)

    ligne.quantite = nouvelle_quantite

    ligne.unite_grammage = request.POST.get(
        'unite_grammage',
        ligne.unite_grammage
    )

    ligne.save()

    messages.success(
        request,
        f"Quantité de {codart} mise à jour."
    )

    return redirect(
        'fiches:fiche_detail',
        code=code
    )


@require_POST
def ligne_add(request, code):
    """Ajouter un nouvel ingrédient à une fiche technique."""

    code_regime = (request.POST.get('code_regime') or '').strip()
    codart = (request.POST.get('codart') or '').strip()
    unite_grammage = (request.POST.get('unite_grammage') or '').strip().upper()
    quantite_brute = request.POST.get('quantite')

    if not (code_regime and codart and unite_grammage and quantite_brute):
        messages.error(request, "Régime, code article, unité et quantité sont obligatoires.")
        return redirect('fiches:fiche_detail', code=code)

    try:
        quantite = float(quantite_brute)
        if quantite <= 0:
            raise ValueError
    except ValueError:
        messages.error(request, "Quantité invalide : entrez un nombre supérieur à 0.")
        return redirect('fiches:fiche_detail', code=code)

    if not NatureArticleCuisine.objects.filter(code=codart).exists():
        messages.error(request, f"Code article '{codart}' introuvable dans le référentiel.")
        return redirect('fiches:fiche_detail', code=code)

    if DetailleFicheTechnique.objects.filter(
        code_fiche_id=code, code_regime=code_regime, codart_id=codart
    ).exists():
        messages.error(request, f"L'ingrédient {codart} existe déjà pour ce régime sur cette fiche.")
        return redirect('fiches:fiche_detail', code=code)

    DetailleFicheTechnique.objects.create(
        code_fiche_id=code,
        code_regime=code_regime,
        codart_id=codart,
        unite_grammage=unite_grammage,
        quantite=quantite,
    )

    messages.success(
        request,
        "Ingrédient ajouté."
    )

    return redirect(
        'fiches:fiche_detail',
        code=code
    )


@require_POST
def ligne_delete(request, code, code_regime, codart):
    """Supprimer un ingrédient d'une fiche technique."""

    DetailleFicheTechnique.objects.filter(
        code_fiche_id=code,
        code_regime=code_regime,
        codart_id=codart,
    ).delete()

    messages.success(
        request,
        "Ingrédient supprimé."
    )

    return redirect(
        'fiches:fiche_detail',
        code=code
    )


# --------------------------------------------------------------------------
# FICHES NUTRITIONNELLES (CIQUAL)
# --------------------------------------------------------------------------

class NutritionListView(ListView):
    model = AlimentNutrition
    template_name = 'fiches/nutrition_list.html'
    context_object_name = 'nutritions'
    paginate_by = 30

    def get_queryset(self):
        qs = AlimentNutrition.objects.select_related(
            'article'
        ).all()

        q = self.request.GET.get('q')

        if q:
            qs = qs.filter(
                Q(article__code__icontains=q) |
                Q(article__designation__icontains=q)
            )

        return qs.order_by(
            'article__designation'
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        ctx['articles_sans_fiche_count'] = (
            NatureArticleCuisine.objects
            .filter(nutrition__isnull=True)
            .count()
        )

        ctx['q'] = self.request.GET.get(
            'q',
            ''
        )

        return ctx


class NutritionCreateView(CreateView):
    model = AlimentNutrition
    form_class = AlimentNutritionForm
    template_name = 'fiches/nutrition_form.html'
    success_url = reverse_lazy(
        'fiches:nutrition_list'
    )

    def form_valid(self, form):
        messages.success(
            self.request,
            "Fiche nutritionnelle créée avec succès."
        )

        return super().form_valid(form)


class NutritionUpdateView(UpdateView):
    model = AlimentNutrition
    form_class = AlimentNutritionForm
    template_name = 'fiches/nutrition_form.html'
    success_url = reverse_lazy(
        'fiches:nutrition_list'
    )

    def form_valid(self, form):
        messages.success(
            self.request,
            "Fiche nutritionnelle mise à jour."
        )

        return super().form_valid(form)


def import_ciqual_view(request):
    """Import en masse d'un fichier CSV type CIQUAL/USDA."""

    resultat = None

    if (
        request.method == 'POST'
        and request.FILES.get('fichier_csv')
    ):
        fichier = request.FILES['fichier_csv']

        decoded = fichier.read().decode(
            'utf-8-sig'
        )

        reader = csv.DictReader(
            io.StringIO(decoded)
        )

        crees = 0
        maj = 0
        erreurs = []

        for i, row in enumerate(
            reader,
            start=2
        ):
            codart = (
                row.get('codart') or ''
            ).strip()

            if not codart:
                erreurs.append(
                    f"Ligne {i} : code article manquant"
                )
                continue

            try:
                article = (
                    NatureArticleCuisine.objects
                    .get(code=codart)
                )

            except NatureArticleCuisine.DoesNotExist:
                erreurs.append(
                    f"Ligne {i} : article '{codart}' "
                    f"introuvable dans Nature_article_Cuisine"
                )
                continue

            defaults = {
                'calories_kcal':
                    row.get('calories_kcal') or 0,

                'proteines_g':
                    row.get('proteines_g') or 0,

                'lipides_g':
                    row.get('lipides_g') or 0,

                'glucides_g':
                    row.get('glucides_g') or 0,

                'fibres_g':
                    row.get('fibres_g') or None,

                'sodium_mg':
                    row.get('sodium_mg') or None,

                'code_ciqual':
                    row.get('code_ciqual') or '',

                'source':
                    row.get('source') or 'CIQUAL',
            }

            obj, created = (
                AlimentNutrition.objects
                .update_or_create(
                    article=article,
                    defaults=defaults
                )
            )

            if created:
                crees += 1
            else:
                maj += 1

        resultat = {
            'crees': crees,
            'maj': maj,
            'erreurs': erreurs,
        }

        messages.success(
            request,
            f"Import terminé : {crees} créées, "
            f"{maj} mises à jour, "
            f"{len(erreurs)} erreur(s)."
        )

    return render(
        request,
        'fiches/nutrition_import.html',
        {'resultat': resultat}
    )