# Rapport d’intégration intermédiaire du 16 décembre 2026

**Décision de passage** — Étape 0 terminée, étape 1 limitée aux services isolés. Attendre la livraison de M3 par son équipe. Aucun changement de contrat M4, de logique métier ou de code de service. Aucune fusion.

Voir [les révisions et le tableau des écarts](inventaire.md) et [les extraits des exécutions](preuves-isolees.txt).

## Résultats isolés

| Service | Environnement de référence pour cet essai | Tests Django | Construction Docker |
|---|---|---|---|
| M1 | Python 3.12.9, PostgreSQL 16 temporaire | 75 réussis, 1 ignoré sur 76 | Réussie après deux délais de téléchargement PyPI |
| M2 | Python 3.12.9, LLM_BACKEND=stub, cas synthétiques | 182 réussis | Réussie |
| M3 | Python 3.12.9, formulaire et simulations | 19 réussis | Échec, Dockerfile entièrement commenté |
| M4 | Image Docker, branche M4-Orchestration | 97 réussis | Réussie |

373 réussites sur 374 tests recensés, en comptant une fois chaque suite. Le second passage détaillé de M1 confirme que test_authorized_workbook_when_supplied est ignoré faute de classeur facultatif. Aucune donnée patient fournie. Les téléchargements PyPI ont provoqué plusieurs échecs initiaux. Les tests M3 ont d’abord utilisé un environnement avec accès aux bibliothèques Python locales. Les tests isolés ne prouvent pas la compatibilité HTTP.

## Blocages et ordre de reprise

1. [M3 nº 1](https://github.com/ai-health-platform/medical-platform-M3/issues/1) — attendre la révision contenant un contrat OpenAPI exploitable, l’API JSON, le client HTTP réel et une image constructible. Vérifier à nouveau le périmètre du classificateur et la gestion de l’état.
2. [M4 nº 1](https://github.com/ai-health-platform/medical_backend_orchestrator_M4/issues/1) — conserver le contrat en l’état sur décision du responsable. Utiliser la branche implémentée pour les contrôles et confirmer la base avant toute PR.
3. Après validation du passage à l’étape 2, reproduire le défaut d’authentification sortante de M4 décrit dans l’inventaire, puis corriger sur branche dédiée. Vérifier le budget cumulé des tentatives M2 et le filtrage des champs internes.
4. Assembler M5 après résolution de ces blocages. Aucun Compose global, scénario Postman, workflow global ou test e2e livré à ce stade.

## Matrice de validation de la plateforme

| Parcours via M3 | Résultat | Motif |
|---|---|---|
| 1. Cardiologie sans contact | Non exécuté | API M3 absente |
| 1b. Confirmation, rejeu, concurrence de créneau | Non exécuté | Client M4 simulé |
| 2. Grippe, sources et avertissement | Non exécuté | Client M4 simulé |
| 3. Question hors domaine | Non exécuté | Client M4 simulé |
| 4. Diagnostic progressif et classement | Non exécuté | État et transport réels non disponibles de bout en bout |
| 5. Urgence au premier appel | Non exécuté | Client M4 simulé |
| 6. Clarification sans appel M4 | Non exécuté | Absence de liaison réelle pour contrôler le compteur |

Les identifiants corrélés, le délai navigateur, la confidentialité des réponses, les jetons absents, invalides ou vides, l’isolation des ports, les pannes partielles, les délais et réessais, les réponses invalides, l’altération de l’état et la recherche globale de secrets ou de données réelles restent à vérifier sur la plateforme. Aucune conclusion de sécurité globale.

## Rejouer les contrôles isolés

Depuis chaque révision de l’inventaire, créer un environnement Python 3.12 distinct. Installer avec python -m pip install -r requirements.txt (requirements-test.txt pour M1). Utiliser uniquement des valeurs temporaires distinctes pour les variables définies par chaque CI et chaque .env.example. Ne jamais versionner le fichier .env.

- M1 requiert PostgreSQL 16 avec un rôle de test autorisé à créer une base. Renseigner POSTGRES_HOST, POSTGRES_PORT, POSTGRES_USER, POSTGRES_DB, POSTGRES_PASSWORD, DJANGO_SECRET_KEY, INTERNAL_TOKEN et STAFF_TOKEN. Exécuter python manage.py test --noinput -v 2.
- M2 utilise LLM_BACKEND=stub, DJANGO_DEBUG=1, DJANGO_SECRET_KEY, DIAGNOSIS_STATE_SECRET et INTERNAL_TOKEN. Laisser DIAG_DATA_FILE absent. Exécuter python manage.py test.
- M3 utilise DJANGO_DEBUG=1 et DJANGO_SECRET_KEY. Exécuter python manage.py test sans clé Groq.
- M4 requiert les paramètres de .github/workflows/ci.yml de M4-Orchestration. Exécuter python manage.py test dans l’image avec ces variables.
- Dans chaque clone, lancer docker build -t integration-m1 . en adaptant le suffixe à chaque module. La relance M3 doit actuellement reproduire l’échec.

La base éphémère du contrôle M1 a été supprimée après la seconde exécution.

## Reproductibilité des essais

La suite M3 a également réussi dans un environnement vierge installé avec uv (19 tests). Pour M2, la référence est l’installation pip réussie. Une installation secondaire avec uv a échoué sur la création du lanceur Windows de NumPy.

Une exécution complémentaire de M4 sur Windows avec deux jetons synthétiques différents de ceux de la CI échoue sur 19 tests sur 97. En rétablissant uniquement M1_INTERNAL_TOKEN et M2_INTERNAL_TOKEN aux valeurs factices de la CI, les 97 tests réussissent dans le même environnement. Les tests de résilience et de simulateurs codent ces valeurs en dur. Ce résultat complémentaire est distinct du décompte des suites de référence. Les jetons de la CI ne doivent pas servir au déploiement.
