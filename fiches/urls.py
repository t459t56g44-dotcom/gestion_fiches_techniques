from django.urls import path

from . import views

app_name = 'fiches'

urlpatterns = [
    path('', views.FicheListView.as_view(), name='fiche_list'),
    path('fiches/ajouter/', views.fiche_create, name='fiche_create'),
    path('fiches/<str:code>/supprimer/', views.fiche_delete, name='fiche_delete'),
    path('fiches/<str:code>/valider/', views.fiche_valider, name='fiche_valider'),
    path('fiches/<str:code>/devalider/', views.fiche_devalider, name='fiche_devalider'),
    path('fiches/<str:code>/', views.FicheDetailView, name='fiche_detail'),
    path('fiches/<str:code>/regime/<str:code_regime>/', views.FicheDetailView, name='fiche_detail_regime'),
    path('fiches/<str:code>/regime/<str:code_regime>/pdf/', views.fiche_pdf, name='fiche_pdf'),

    path('fiches/<str:code>/lignes/ajouter/', views.ligne_add, name='ligne_add'),
    path('fiches/<str:code>/lignes/<str:code_regime>/<str:codart>/modifier/', views.ligne_update, name='ligne_update'),
    path('fiches/<str:code>/lignes/<str:code_regime>/<str:codart>/supprimer/', views.ligne_delete, name='ligne_delete'),

    path('nutrition/', views.NutritionListView.as_view(), name='nutrition_list'),
    path('nutrition/ajouter/', views.NutritionCreateView.as_view(), name='nutrition_create'),
    path('nutrition/<str:pk>/modifier/', views.NutritionUpdateView.as_view(), name='nutrition_update'),
    path('nutrition/importer-ciqual/', views.import_ciqual_view, name='nutrition_import'),
]