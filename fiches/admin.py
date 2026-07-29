from django.contrib import admin

from .models import AlimentNutrition, DetailleFicheTechnique, FicheTechnique, NatureArticleCuisine


@admin.register(NatureArticleCuisine)
class NatureArticleCuisineAdmin(admin.ModelAdmin):
    list_display = ('code', 'designation', 'unimes', 'coddep', 'a_une_fiche_nutritionnelle')
    search_fields = ('code', 'designation')
    list_filter = ('coddep', 'unimes')


@admin.register(FicheTechnique)
class FicheTechniqueAdmin(admin.ModelAdmin):
    list_display = ('code', 'designation', 'nombre_personne', 'actif', 'valider', 'cout_total_fiche')
    search_fields = ('code', 'designation')
    list_filter = ('actif', 'valider')


@admin.register(DetailleFicheTechnique)
class DetailleFicheTechniqueAdmin(admin.ModelAdmin):
    list_display = ('code_fiche', 'code_regime', 'codart', 'quantite', 'unite_grammage', 'prix')
    search_fields = ('code_fiche__code', 'codart__code')
    list_filter = ('code_regime',)


@admin.register(AlimentNutrition)
class AlimentNutritionAdmin(admin.ModelAdmin):
    list_display = ('article', 'calories_kcal', 'proteines_g', 'lipides_g', 'glucides_g', 'source')
    search_fields = ('article__code', 'article__designation')
    list_filter = ('source',)
