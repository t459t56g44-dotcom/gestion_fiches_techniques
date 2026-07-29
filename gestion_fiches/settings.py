"""
Configuration Django - Application "Fiches Techniques & Calcul Nutritionnel"
Stage d'été - Intégration CIQUAL dans le module Gestion des fiches techniques.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# SECURITE
# --------------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'dev-only-secret-key-change-me-before-production'
)
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

# --------------------------------------------------------------------------
# APPLICATIONS
# --------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    'crispy_forms',
    'crispy_bootstrap5',
    'django_filters',

    'fiches',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'gestion_fiches.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'gestion_fiches.wsgi.application'

# --------------------------------------------------------------------------
# BASE DE DONNEES - SQL Server (base existante GClinique_MarocOLIV)
# Utilise le driver mssql-django (ODBC). Adapter les variables d'env
# selon le poste (ex: SQLEXPRESS en authentification Windows, ou un
# serveur distant en authentification SQL).
# --------------------------------------------------------------------------
DATABASES = {
    'default': {
        'ENGINE': 'mssql',
        'NAME': os.environ.get('DB_NAME', 'GClinique_MarocOLIV'),
        'HOST': os.environ.get('DB_HOST', r'MARIAMPC\SQLEXPRESS'),
        'PORT': os.environ.get('DB_PORT', ''),
        # Laisser vides pour utiliser l'authentification Windows intégrée
        # (Trusted_Connection). Renseigner USER/PASSWORD pour une
        # authentification SQL Server classique.
        'USER': os.environ.get('DB_USER', ''),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'OPTIONS': {
            'driver': 'ODBC Driver 17 for SQL Server',
            'extra_params': (
                'TrustServerCertificate=yes;'
                + ('Trusted_Connection=yes;' if not os.environ.get('DB_USER') else '')
            ),
        },
    }
}

# --------------------------------------------------------------------------
# INTERNATIONALISATION
# --------------------------------------------------------------------------
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Casablanca'
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# FICHIERS STATIQUES
# --------------------------------------------------------------------------
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'fiches' / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# --------------------------------------------------------------------------
# CRISPY FORMS (rendu Bootstrap 5)
# --------------------------------------------------------------------------
CRISPY_ALLOWED_TEMPLATE_PACKS = 'bootstrap5'
CRISPY_TEMPLATE_PACK = 'bootstrap5'

# --------------------------------------------------------------------------
# PARAMETRES METIER - Calcul nutritionnel
# --------------------------------------------------------------------------
# Facteurs de conversion approximatifs vers grammes, utilisés lorsque
# l'unité de grammage de la fiche ne correspond pas directement à des
# grammes. A affiner par unité/aliment si nécessaire (ex: densité réelle).
UNITES_VERS_GRAMMES = {
    'KG': 1000,
    'GR': 1,
    'G': 1,
    'LT': 1000,   # approximation 1 L =~ 1000 g (densité eau)
    'L': 1000,
    'CL': 10,
    'ML': 1,
    # 'UN' (unité/pièce) nécessite un poids_unitaire_g renseigné sur
    # la fiche nutritionnelle de l'aliment -> voir fiches/services.py
}

LOGIN_URL = '/admin/login/'
