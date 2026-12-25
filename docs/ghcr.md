# Déploiement GHCR

Chaque service M1 à M4 publie son image Linux amd64 sous ghcr.io/ai-health-platform/<nom-du-dépôt-en-minuscules> après ses tests sur un push autorisé. Le tag sha-<SHA Git complet> permet de sélectionner une révision. Le tag integration suit les branches integration/ghcr-m1 et integration/fix-m2 à fix-m4. Le tag main est alimenté après fusion sur main. Une PR seule ne publie rien. M5 assemble les quatre services et postgres:16.

## Autorisations

Garder les packages privés. Pour chacun, ouvrir Package settings → Manage Actions access → Add repository et donner Read à medical-global-orchestration. Le job registry de M5 emploie son GITHUB_TOKEN en lecture. Le job optionnel sources conserve MEDICAL_REPOS_READ pour comparer les contrats des dépôts et scanner les sources. Les tests GHCR utilisent les images publiées au moment du lancement de M5. Un push dans un service ne redémarre aucune machine.

Sur le poste de démonstration, utiliser un compte autorisé à lire les quatre packages. Lancer `docker login ghcr.io -u VOTRE_LOGIN` et saisir un jeton GitHub classique read:packages dans l'invite masquée. Ne jamais le placer dans .env ni dans Git.

## Démarrage et mise à jour

Depuis M5, lancer `python scripts/up.py --ghcr` ou sous Windows `py -3.12 scripts/up.py --ghcr`. Le script crée .env si absent, valide les réseaux et les jetons, télécharge les quatre images avant de recréer les services, attend les healthchecks et teste une question sur http://127.0.0.1:8003. Le modèle par défaut est simulé. Le volume de données existant est réutilisé. Le mode Ollama reste une commande distincte.

Pour figer une sélection, définir M1_TAG, M2_TAG, M3_TAG et M4_TAG dans .env avec les tags sha-… voulus puis relancer. Après les quatre fusions, définir GHCR_CHANNEL=main et retirer les surcharges individuelles. La CI M5 sur main sélectionne déjà main. Fusionner M5 en dernier. Pour arrêter sans supprimer les données, utiliser `docker compose -f docker-compose.yml -f docker-compose.ghcr.yml down`.

Pour Ollama sur une pile GHCR, lancer `python scripts/ollama.py --ghcr` puis `python e2e/local_model.py`. Pour la qualification complète sur les images publiées, scénarios et pannes compris, lancer `python scripts/validate.py --ghcr`. Les scripts relancés pendant les pannes réutilisent alors les images GHCR au lieu de reconstruire depuis les sources.

En cas de denied ou unauthorized, contrôler les droits de lecture et le login. En cas de manifest unknown, vérifier le tag dans la CI du service. Pour une construction depuis Git, utiliser le mode sans --ghcr, avec M1_REF correspondant à la branche locale.

Option Groq (API cloud) : ajouter `GROQ_API_KEY=...` dans `.env`, puis démarrer avec `COMPOSE_FILE=docker-compose.yml;docker-compose.ghcr.yml;docker-compose.groq.yml` (séparateur `:` hors Windows) et lancer `python e2e/local_model.py`. Le modèle par défaut est `openai/gpt-oss-20b`, modifiable par `GROQ_MODEL`. Avec cette option, M2 (réponses) et M3 (compréhension des messages) sortent vers Internet, uniquement vers Groq et avec des données fictives ; sans Groq, M3 revient à ses mots-clés.
