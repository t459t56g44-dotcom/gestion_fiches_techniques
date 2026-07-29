import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        # Modeles miroir (managed=False) : aucune operation SQL n'est émise
        # par Django pour ces tables (elles existent déjà). On les déclare
        # tout de même ici pour que l'ORM connaisse leur état historique.
        migrations.CreateModel(
            name='NatureArticleCuisine',
            fields=[
                ('code', models.CharField(db_column='Code', max_length=20, primary_key=True, serialize=False)),
                ('designation', models.CharField(blank=True, db_column='Designation', max_length=100, null=True)),
                ('unimes', models.CharField(db_column='unimes', max_length=10)),
                ('taux_chute', models.DecimalField(db_column='Taux_chute', decimal_places=3, default=0, max_digits=18)),
                ('coddep', models.CharField(blank=True, db_column='CodDep', default='', max_length=2)),
            ],
            options={
                'verbose_name': 'Article de cuisine',
                'verbose_name_plural': 'Articles de cuisine',
                'db_table': 'Nature_article_Cuisine',
                'ordering': ['designation'],
                'managed': False,
            },
        ),
        migrations.CreateModel(
            name='FicheTechnique',
            fields=[
                ('code', models.CharField(db_column='Code', max_length=10, primary_key=True, serialize=False)),
                ('designation', models.CharField(db_column='Designation', max_length=100)),
                ('code_composition', models.CharField(blank=True, db_column='Code_Composition', default='', max_length=2)),
                ('nombre_personne', models.DecimalField(db_column='Nombre_Personne', decimal_places=0, max_digits=18)),
                ('version', models.DecimalField(db_column='Version', decimal_places=0, default=1, max_digits=18)),
                ('user_create', models.CharField(blank=True, db_column='User_Create', default='', max_length=50)),
                ('date_creation', models.DateTimeField(db_column='Date_Creation')),
                ('actif', models.BooleanField(db_column='Actif', default=True)),
                ('prix_achat_ht', models.DecimalField(blank=True, db_column='Prix_Achat_HT', decimal_places=3, max_digits=18, null=True)),
                ('code_prest', models.CharField(blank=True, db_column='Code_Prest', max_length=50, null=True)),
                ('cout_total_fiche', models.DecimalField(db_column='Cout_total_fiche', decimal_places=3, default=0, max_digits=18)),
                ('valider', models.BooleanField(db_column='valider', default=False)),
                ('user_valide', models.CharField(blank=True, db_column='user_valide', max_length=20, null=True)),
                ('date_valide', models.DateTimeField(blank=True, db_column='date_valide', null=True)),
                ('user_devalide', models.CharField(blank=True, db_column='user_Devalide', max_length=20, null=True)),
                ('date_devalide', models.DateTimeField(blank=True, db_column='date_Devalide', null=True)),
            ],
            options={
                'verbose_name': 'Fiche technique',
                'verbose_name_plural': 'Fiches techniques',
                'db_table': 'Fiche_technique',
                'ordering': ['code'],
                'managed': False,
            },
        ),
        migrations.CreateModel(
            name='DetailleFicheTechnique',
            fields=[
                ('code_regime', models.CharField(db_column='Code_regime', max_length=8)),
                ('unite_grammage', models.CharField(db_column='Unite_Grammage', max_length=2)),
                ('quantite', models.DecimalField(db_column='Quantite', decimal_places=3, max_digits=18)),
                ('prix', models.DecimalField(blank=True, db_column='prix', decimal_places=3, max_digits=18, null=True)),
                ('code_fiche', models.ForeignKey(db_column='Code_Fiche', on_delete=django.db.models.deletion.CASCADE, related_name='lignes', to='fiches.fichetechnique', to_field='code')),
                ('codart', models.ForeignKey(db_column='Codart', on_delete=django.db.models.deletion.PROTECT, primary_key=True, related_name='lignes_fiches', serialize=False, to='fiches.naturearticlecuisine', to_field='code')),
            ],
            options={
                'verbose_name': 'Ligne de fiche technique',
                'verbose_name_plural': 'Lignes de fiche technique',
                'db_table': 'Detaille_Fiche_Technique',
                'unique_together': {('code_fiche', 'code_regime', 'codart')},
                'managed': False,
            },
        ),
        # --------------------------------------------------------------
        # NOUVELLE TABLE (managed=True) : creee reellement par cette
        # migration lors du "python manage.py migrate".
        # --------------------------------------------------------------
        migrations.CreateModel(
            name='AlimentNutrition',
            fields=[
                ('calories_kcal', models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name='Calories (kcal/100g)')),
                ('proteines_g', models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name='Protéines (g/100g)')),
                ('lipides_g', models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name='Lipides (g/100g)')),
                ('glucides_g', models.DecimalField(decimal_places=2, default=0, max_digits=8, verbose_name='Glucides (g/100g)')),
                ('fibres_g', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='Fibres (g/100g)')),
                ('sodium_mg', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='Sodium (mg/100g)')),
                ('poids_unitaire_g', models.DecimalField(blank=True, decimal_places=2, help_text="Renseigner uniquement si l'article se grammage à l'unité (UN).", max_digits=8, null=True, verbose_name="Poids moyen d'une unité (g)")),
                ('source', models.CharField(choices=[('CIQUAL', 'CIQUAL (ANSES)'), ('USDA', 'USDA FoodData Central'), ('MANUEL', 'Saisie manuelle')], default='CIQUAL', max_length=10)),
                ('code_ciqual', models.CharField(blank=True, default='', max_length=20, verbose_name="Code CIQUAL/USDA d'origine")),
                ('date_maj', models.DateTimeField(auto_now=True)),
                ('article', models.OneToOneField(db_column='codart', on_delete=django.db.models.deletion.CASCADE, primary_key=True, related_name='nutrition', serialize=False, to='fiches.naturearticlecuisine', to_field='code')),
            ],
            options={
                'verbose_name': 'Fiche nutritionnelle',
                'verbose_name_plural': 'Fiches nutritionnelles',
                'db_table': 'Aliment_Nutrition',
                'ordering': ['article__designation'],
                'managed': True,
            },
        ),
    ]
