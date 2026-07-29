# Gestion des Fiches Techniques & Calcul Nutritionnel (CIQUAL)

Application Django + SQL Server + Bootstrap 5, réalisée dans le cadre du
stage d'été : évolution du module **Gestion des fiches techniques** avec
un calcul automatique des valeurs nutritionnelles (calories, protéines,
lipides, glucides, fibres...) à partir d'une base type **CIQUAL (ANSES)**
ou **USDA FoodData Central**.

Elle se branche sur la base SQL Server **existante** `GClinique_MarocOLIV`
(vue dans votre capture SSMS) **sans en modifier le schéma** : les tables
`Fiche_technique`, `Detaille_Fiche_Technique` et `Nature_article_Cuisine`
sont lues/écrites telles quelles. Une seule table est ajoutée :
`Aliment_Nutrition`.

## 1. Architecture

```
gestion_fiches_techniques/
├── manage.py
├── requirements.txt
├── data/ciqual_sample.csv          # exemple de fichier d'import CIQUAL
├── gestion_fiches/                 # config Django (settings, urls)
└── fiches/
    ├── models.py                   # modèles miroir + Aliment_Nutrition
    ├── services.py                 # calcul_nutrition_fiche() = le coeur métier
    ├── views.py / forms.py / urls.py
    ├── admin.py
    ├── management/commands/import_ciqual.py
    └── templates/fiches/*.html     # Bootstrap 5
```

### Pourquoi 2 catégories de modèles ?

| Modèle | `managed` | Rôle |
|---|---|---|
| `NatureArticleCuisine`, `FicheTechnique`, `DetailleFicheTechnique` | `False` | "Mirroir" des tables **existantes**. Django ne les crée/modifie jamais (pas de `CREATE TABLE`, pas d'`ALTER`). |
| `AlimentNutrition` | `True` | Nouvelle table créée par la migration Django : la fiche nutritionnelle CIQUAL de chaque article (1 ligne par `Codart`). |

⚠️ **Point technique important** : `Detaille_Fiche_Technique` a une clé
primaire **composite** (`Code_Fiche`, `Code_regime`, `Codart`). Django ne
gérant pas nativement les clés composites sur cette version, le champ
`codart` est déclaré `primary_key=True` uniquement pour satisfaire l'ORM,
mais **`save()` et `delete()` sont surchargés** dans `models.py` pour
toujours filtrer sur les 3 colonnes réelles — aucun risque d'écraser la
mauvaise ligne.

## 2. Calcul nutritionnel (le coeur du stage)

Logique dans `fiches/services.py::calculer_nutrition_fiche()` :

1. Pour chaque ligne de `Detaille_Fiche_Technique` (fiche + régime donnés) :
   - on récupère la fiche `Aliment_Nutrition` de l'article (valeurs / 100 g) ;
   - on convertit `Quantite` + `Unite_Grammage` en grammes
     (`KG→×1000`, `LT→×1000` approximatif, `UN→poids_unitaire_g`...) ;
   - `valeur_ingredient = valeur_100g × grammes / 100`.
2. Les valeurs de toutes les lignes sont sommées → **totaux de la recette**.
3. Chaque total est divisé par `Nombre_Personne` → **valeurs par portion**.
4. Les ingrédients sans fiche CIQUAL associée sont listés séparément et
   signalés à l'écran (bandeau orange), sans bloquer le calcul du reste.

Cela reproduit exactement l'exemple du cahier des charges :
`Ail, 20 g → Calories = (149 × 20) / 100 = 29,8 kcal`, et affiche en plus
du `Coût total` : `Calories recette`, `Calories / personne`, `Protéines`,
`Glucides`, `Lipides`, `Fibres`.

## 3. Installation

### Pré-requis
- Python 3.11+
- SQL Server (celui de la capture : `MARIAMPC\SQLEXPRESS`) avec la base
  `GClinique_MarocOLIV` déjà en place.
- **ODBC Driver 17 for SQL Server** installé sur la machine
  (`ODBC Driver 17 for SQL Server` ou 18, à adapter dans `settings.py`).

### Étapes

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### Configuration de la connexion (variables d'environnement)

Par défaut, `gestion_fiches/settings.py` utilise l'**authentification
Windows intégrée** (comme dans votre capture SSMS, "Windows
Authentication") sur `MARIAMPC\SQLEXPRESS`. Pour un autre poste/serveur,
définissez ces variables avant de lancer le serveur :

```bash
set DB_HOST=MARIAMPC\SQLEXPRESS
set DB_NAME=GClinique_MarocOLIV
REM Authentification SQL Server classique (sinon laisser vide = Windows Auth)
set DB_USER=
set DB_PASSWORD=
```

### Migration (crée uniquement la table Aliment_Nutrition)

```bash
python manage.py migrate
python manage.py createsuperuser
```

### Import des données CIQUAL (exemple fourni)

```bash
python manage.py import_ciqual data/ciqual_sample.csv
```

Ou via l'interface web : menu **"Importer CIQUAL"**.

### Lancement

```bash
python manage.py runserver
```

- Liste des fiches techniques : `http://127.0.0.1:8000/`
- Détail + calcul nutritionnel : cliquer sur une fiche
- Base nutritionnelle (CRUD) : `http://127.0.0.1:8000/nutrition/`
- Admin Django : `http://127.0.0.1:8000/admin/`

## 4. Format du fichier CSV d'import CIQUAL

```csv
codart,calories_kcal,proteines_g,lipides_g,glucides_g,fibres_g,sodium_mg,code_ciqual,source
HACND0001,149,6.4,0.5,33,2.1,4,20047,CIQUAL
HAIU0002,884,0,100,0,0,2,17120,CIQUAL
```

`codart` doit correspondre à un code déjà présent dans
`Nature_article_Cuisine`. Les lignes dont le code est introuvable sont
signalées mais n'interrompent pas l'import.

## 5. Pistes d'évolution possibles

- Récupérer automatiquement les codes CIQUAL par nom d'aliment via
  l'API `ciqual` (ou en chargeant le fichier `Table Ciqual` officiel).
- Ajouter un vrai référentiel de densités par unité (`LT`, `UN`) pour
  fiabiliser la conversion en grammes.
- Ajouter des seuils/alertes nutritionnels par type de régime (ex :
  sodium max pour un régime "sans sel").
- Générer un export PDF plus riche (logo, filigrane, mise en page
  paysage) via `xhtml2pdf` (déjà intégré) ou WeasyPrint si un
  environnement Linux est disponible en production.
