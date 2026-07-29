"""
Commande d'import en masse d'une base nutritionnelle type CIQUAL/USDA.

Usage :
    python manage.py import_ciqual data/ciqual_sample.csv
"""
import csv

from django.core.management.base import BaseCommand, CommandError

from fiches.models import AlimentNutrition, NatureArticleCuisine


class Command(BaseCommand):
    help = "Importe un fichier CSV de valeurs nutritionnelles (CIQUAL/USDA) dans Aliment_Nutrition."

    def add_arguments(self, parser):
        parser.add_argument('fichier', type=str, help='Chemin du fichier CSV à importer')

    def handle(self, *args, **options):
        chemin = options['fichier']
        try:
            f = open(chemin, encoding='utf-8-sig')
        except OSError as exc:
            raise CommandError(f"Impossible d'ouvrir le fichier : {exc}")

        with f:
            reader = csv.DictReader(f)
            crees, maj, erreurs = 0, 0, 0

            for i, row in enumerate(reader, start=2):
                codart = (row.get('codart') or '').strip()
                if not codart:
                    self.stderr.write(f"Ligne {i} : code article manquant, ignorée.")
                    erreurs += 1
                    continue
                try:
                    article = NatureArticleCuisine.objects.get(code=codart)
                except NatureArticleCuisine.DoesNotExist:
                    self.stderr.write(f"Ligne {i} : article '{codart}' introuvable, ignorée.")
                    erreurs += 1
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
                _, created = AlimentNutrition.objects.update_or_create(article=article, defaults=defaults)
                if created:
                    crees += 1
                else:
                    maj += 1

        self.stdout.write(self.style.SUCCESS(
            f"Import terminé : {crees} créées, {maj} mises à jour, {erreurs} erreur(s)."
        ))
