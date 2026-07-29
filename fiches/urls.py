from django.urls import path

from . import views

app_name = 'fiches'

urlpatterns = [
    path('', views.FicheListView.as_view(), name='fiche_list'),
    path('fiches/<str:code>/', views.FicheDetailView, name='fiche_detail'),
    path('fiches/<str:code>/regime/<str:code_regime>/', views.FicheDetailView, name='fiche_detail_regime'),
    path('fiches/<str:code>/regime/<str:code_regime>/pdf/', views.fiche_pdf, name='fiche_pdf'),

    path('nutrition/', views.NutritionListView.as_view(), name='nutrition_list'),
    path('nutrition/ajouter/', views.NutritionCreateView.as_view(), name='nutrition_create'),
    path('nutrition/<str:pk>/modifier/', views.NutritionUpdateView.as_view(), name='nutrition_update'),
    path('nutrition/importer-ciqual/', views.import_ciqual_view, name='nutrition_import'),
]
