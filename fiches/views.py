import csv
import io

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from .forms import AlimentNutritionForm, FicheFiltreForm
from .models import AlimentNutrition, DetailleFicheTechnique, FicheTechnique, NatureArticleCuisine
from .services import calculer_nutrition_fiche


# --------------------------------------------------------------------------
# FICHES TECHNIQUES
# --------------------------------------------------------------------------

class FicheListView(ListView):
    """Equivalent Web de l'écran 'GESTION DES FICHES TECHNIQUES' (capture
    fournie) : filtres Actif / Non-actif / Tous et Etat Validée / Non
    validée / Tous, plus une recherche libre.
    """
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
                qs = qs.filter(Q(code__icontains=q) | Q(designation__icontains=q))
            if etat == 'valide':
                qs = qs.filter(valider=True)
            elif etat == 'non_valide':
                qs = qs.filter(valider=False)
            if actif == 'actif':
                qs = qs.filter(actif=True)
            elif actif == 'non_actif':
                qs = qs.filter(actif=False)
        return qs.order_by('code')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['filtre_form'] = FicheFiltreForm(self.request.GET or None)
        return ctx


def FicheDetailView(request, code, code_regime=None):
    """Vue détail d'une fiche technique : liste des ingrédients (comme la
    fenêtre 'MODIFICATION D'UNE FICHE TECHNIQUE') + bloc nutritionnel
    calculé automatiquement (Calories, Protéines, Lipides, Glucides...).
    """
    fiche = get_object_or_404(FicheTechnique, code=code)
    regimes_disponibles = list(fiche.regimes())

    if code_regime is None:
        code_regime = regimes_disponibles[0] if regimes_disponibles else None

    nutrition = None
    lignes = []
    cout_par_personne = None
    if code_regime:
        lignes = list(
            DetailleFicheTechnique.objects.filter(code_fiche=fiche, code_regime=code_regime)
            .select_related('codart', 'codart__nutrition')
            .order_by('codart__designation')
        )
        nutrition = calculer_nutrition_fiche(fiche, code_regime)
        if fiche.nombre_personne:
            cout_par_personne = fiche.cout_total_fiche / fiche.nombre_personne

    context = {
        'fiche': fiche,
        'lignes': lignes,
        'nutrition': nutrition,
        'code_regime': code_regime,
        'regimes_disponibles': regimes_disponibles,
        'cout_par_personne': cout_par_personne,
    }
    return render(request, 'fiches/fiche_detail.html', context)


def fiche_pdf(request, code, code_regime):
    """Export PDF de la fiche technique + son bilan nutritionnel."""
    fiche = get_object_or_404(FicheTechnique, code=code)
    lignes = list(
        DetailleFicheTechnique.objects.filter(code_fiche=fiche, code_regime=code_regime)
        .select_related('codart', 'codart__nutrition')
        .order_by('codart__designation')
    )
    nutrition = calculer_nutrition_fiche(fiche, code_regime)

    html = render(request, 'fiches/fiche_pdf.html', {
        'fiche': fiche, 'lignes': lignes, 'nutrition': nutrition, 'code_regime': code_regime,
    }).content.decode('utf-8')

    try:
        from xhtml2pdf import pisa
    except ImportError:
        return HttpResponse(
            "Le module 'xhtml2pdf' n'est pas installé (voir requirements.txt).",
            status=500,
        )

    buffer = io.BytesIO()
    pisa.CreatePDF(src=html, dest=buffer)
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="fiche_{fiche.code}_{code_regime}.pdf"'
    return response


# --------------------------------------------------------------------------
# FICHES NUTRITIONNELLES (CIQUAL)
# --------------------------------------------------------------------------

class NutritionListView(ListView):
    model = AlimentNutrition
    template_name = 'fiches/nutrition_list.html'
    context_object_name = 'nutritions'
    paginate_by = 30

    def get_queryset(self):
        qs = AlimentNutrition.objects.select_related('article').all()
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(Q(article__code__icontains=q) | Q(article__designation__icontains=q))
        return qs.order_by('article__designation')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['articles_sans_fiche_count'] = NatureArticleCuisine.objects.filter(nutrition__isnull=True).count()
        ctx['q'] = self.request.GET.get('q', '')
        return ctx


class NutritionCreateView(CreateView):
    model = AlimentNutrition
    form_class = AlimentNutritionForm
    template_name = 'fiches/nutrition_form.html'
    success_url = reverse_lazy('fiches:nutrition_list')

    def form_valid(self, form):
        messages.success(self.request, "Fiche nutritionnelle créée avec succès.")
        return super().form_valid(form)


class NutritionUpdateView(UpdateView):
    model = AlimentNutrition
    form_class = AlimentNutritionForm
    template_name = 'fiches/nutrition_form.html'
    success_url = reverse_lazy('fiches:nutrition_list')

    def form_valid(self, form):
        messages.success(self.request, "Fiche nutritionnelle mise à jour.")
        return super().form_valid(form)


def import_ciqual_view(request):
    """Import en masse d'un fichier CSV type CIQUAL/USDA.

    Format attendu (en-têtes) :
        codart,calories_kcal,proteines_g,lipides_g,glucides_g,fibres_g,sodium_mg,code_ciqual,source

    'codart' doit correspondre à un code déjà présent dans
    Nature_article_Cuisine (référentiel existant).
    """
    resultat = None
    if request.method == 'POST' and request.FILES.get('fichier_csv'):
        fichier = request.FILES['fichier_csv']
        decoded = fichier.read().decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(decoded))

        crees, maj, erreurs = 0, 0, []
        for i, row in enumerate(reader, start=2):
            codart = (row.get('codart') or '').strip()
            if not codart:
                erreurs.append(f"Ligne {i} : code article manquant")
                continue
            try:
                article = NatureArticleCuisine.objects.get(code=codart)
            except NatureArticleCuisine.DoesNotExist:
                erreurs.append(f"Ligne {i} : article '{codart}' introuvable dans Nature_article_Cuisine")
                continue

            defaults = {
                'calories_kcal': row.get('calories_kcal') or 0,
                'proteines_g': row.get('proteines_g') or 0,
                'lipides_g': row.get('lipides_g') or 0,
                'glucides_g': row.get('glucides_g') or 0,
                'fibres_g': row.get('fibres_g') or None,
                'sodium_mg': row.get('sodium_mg') or None,
                'code_ciqual': row.get('code_ciqual') or '',
                'source': row.get('source') or 'CIQUAL',
            }
            obj, created = AlimentNutrition.objects.update_or_create(article=article, defaults=defaults)
            if created:
                crees += 1
            else:
                maj += 1

        resultat = {'crees': crees, 'maj': maj, 'erreurs': erreurs}
        messages.success(request, f"Import terminé : {crees} créées, {maj} mises à jour, {len(erreurs)} erreur(s).")

    return render(request, 'fiches/nutrition_import.html', {'resultat': resultat})
