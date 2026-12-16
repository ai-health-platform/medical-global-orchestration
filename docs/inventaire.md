# Inventaire du 16 décembre 2026

Les cinq clones sont côte à côte. Les noms courts M1 à M4 correspondent dans l’ordre aux services rendez-vous, connaissances, interface et orchestration. M5 a été créé privé avec son seul README.

| Dépôt et révision | Port et destinations | Configuration et délais en secondes | Contrat et format | Python, Django, image et CI |
|---|---|---|---|---|
| medical_appointment_M1 main c06b12b | 8001, OpenAPI localhost, PostgreSQL 16 sur 127.0.0.1:5432 à remplacer par db | POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, INTERNAL_TOKEN, TIME_ZONE=Africa/Casablanca, DEMO_SEED désactivé | /health et POST /v1/appointments/requests, JSON outcome confirmed, needs_information ou slot_unavailable. Rang de passage et heure estimée, ne pas utiliser v2 | 3.12, 5.2.x, Docker et CI présents |
| medical_knowledge_service_M2 main ff694bc | m2:8002, index local construit au démarrage | INTERNAL_TOKEN, DIAGNOSIS_STATE_SECRET, LLM_BACKEND=stub, LLM_TIMEOUT_S=15, INDEX_DIR | /health, POST /v1/questions/general (sources vides, fallback, disclaimer_required) et /v1/diagnosis/steps (in_progress, final, emergency, maximum 5 hypothèses) | 3.12, 5.2.x, Docker et CI présents |
| medical-platform-M3 main et user_story1 66c61a6 | 8003 prévu, M4_BASE_URL=http://m4:8004 | M4_INTERNAL_TOKEN, M4_TIMEOUT_S=30 déclarés mais client simulé | Formulaire HTML sur /, UUID généré, état en session. /api/v1/messages et /api/v1/health seulement annoncés en commentaire. Aucun schéma OpenAPI exploitable | 3.12 envisagé, Django 5.2.x, Dockerfile et CI entièrement commentés |
| medical_backend_orchestrator_M4 main 0c9c92b | 8004 prévu | dépendances commentées | squelette | Dockerfile et CI commentés |
| medical_backend_orchestrator_M4 M4-Orchestration dd225b3 | 8004, OpenAPI 127.0.0.1, M1_BASE_URL=http://m1:8001, M2_BASE_URL=http://m2:8002 | INTERNAL_TOKEN, M1_INTERNAL_TOKEN, M2_INTERNAL_TOKEN, M1_TIMEOUT_S=5, M2_GENERAL_TIMEOUT_S=20, M2_DIAGNOSIS_TIMEOUT_S=10 | JSON /v1/orchestrate, /v1/routes, /health | 3.12, Django 5.2.18, Docker et CI présents |
| medical-global-orchestration | seul 8003 à publier | aucune configuration initiale | aucune copie initiale | aucune CI ni dépendance initiale |

Les quatre exemples déclarent DJANGO_SECRET_KEY, DJANGO_DEBUG et DJANGO_ALLOWED_HOSTS. M1 et M4 limitent les hôtes à localhost et 127.0.0.1, M2 et M3 laissent la liste vide. Prévoir chaque nom DNS interne et les hôtes des sondes. Les valeurs factices répétées ne séparent pas les trois liaisons. Le jeton sortant de chaque client doit correspondre au seul INTERNAL_TOKEN de sa cible.

## Points bloquants

- M3 config/urls.py et webapp/urls.py ne branchent aucune API JSON. webapp/services/orchestration_client.py fabrique les réponses. Définir une API publique nécessite une décision de contrat.
- M4 est évalué sur la branche implémentée, sans fusion. Un clone par défaut livre le squelette.
- Deux tentatives générales de 20 s peuvent dépasser les 30 s de M3. Vérifier le budget total avant validation.
- Les fichiers de référence sont README.md, docs/openapi.yaml, requirements*.txt, Dockerfile, .env.example et .github/workflows/ci.yml de chaque service. Cet inventaire statique ne prouve aucun parcours.

## Compléments vérifiés dans le code

- M4 orchestrator/clients.py envoie Authorization avec le schéma Bearer. M1 et M2 lisent exclusivement X-Internal-Token dans core/middleware.py. tests/test_resilience.py et tests/test_simulators_contract.py dans M4 entérinent le mauvais en-tête. Reproduire avec des requêtes interceptées pour les deux cibles avant correction.
- M4 requiert request_id, intent et message. La limite documentée de request_id est de 255 caractères pour M4 contre 100 pour M1. Le format req-xxxxxxxx tient dans les deux. M4 renvoie un champ service et une enveloppe imbriquée. Vérifier leur filtrage par M3.
- M3 webapp/services/intent_classifier.py exige GROQ_API_KEY, absente du modèle de configuration. Le prompt mentionne encore une intention abandonnée et définit general_question autour de la plateforme. M2 en mode stub ne remplace pas ce classificateur. Aucun appel à un modèle distant n’est nécessaire aux tests isolés.
- M4 documente encore une intention abandonnée et des intentions supplémentaires. Ne pas ajouter de route. La table par défaut déclare les trois routes attendues.
- M2 utilise les cas de test en l’absence de DIAG_DATA_FILE. Ne fournir aucun dossier patient.
