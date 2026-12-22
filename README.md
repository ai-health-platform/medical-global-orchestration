## Démarrage depuis GitHub Container Registry

Seul le dépôt M5 est nécessaire avec Docker Compose récent et Python 3.12. Après authentification Docker sur ghcr.io, lancer depuis M5

```sh
python scripts/up.py --ghcr
```

Voir [accès, versions et dépannage GHCR](docs/ghcr.md). Le mode utilise la même base et le même port que le lancement depuis les sources.

# Intégration locale de la plateforme médicale

Démonstration universitaire sur données fictives. Python 3.12, Git authentifié sur les quatre dépôts privés et Docker Compose récent avec prise en charge de !override sont nécessaires. Depuis ce dossier, exécuter

```sh
python scripts/up.py
```

Sous Windows, utiliser `py -3.12 scripts/up.py`. Le script crée un fichier .env local s’il manque, clone les services absents à côté de M5, vérifie les références et les contrats, construit les conteneurs et contrôle leur santé. Ouvrir la plateforme [Orya](http://127.0.0.1:8003/), puis créer un compte fictif sur la page d’inscription (ou utiliser M3_DEMO_USERNAME et M3_DEMO_PASSWORD s’ils sont renseignés dans .env). Les comptes de M3 et l’historique de leurs conversations (liste dans la barre latérale, suppression une par une) sont conservés dans le volume m3-accounts. Aucun autre port de la pile n’est publié.

Pour tout relancer, y compris les arrêts temporaires de M1 et M2 et la réservation fictive, exécuter **uniquement sur cette pile locale de test**

```sh
python scripts/validate.py
```

La pile reste active à la fin. Ne pas utiliser avec des données personnelles. Le classificateur et le générateur utilisent des doublures locales déterministes. La plateforme ne donne aucun avis médical validé.

## Réponses générales avec Ollama local

Après le démarrage standard, si Docker Desktop et Ollama sont installés sur le même PC avec llama3.1:latest déjà disponible, exécuter

    python scripts/ollama.py
    python e2e/local_model.py

La première commande préchauffe le modèle et recrée uniquement M2 avec la surcharge docker-compose.ollama.yml. La seconde vérifie trois réponses distinctes et le repli hors domaine. Ce mode donne un accès réseau sortant supplémentaire à M2, sans publier de port. Il utilise uniquement le serveur Ollama de l’hôte pour la génération. Utiliser exclusivement des données fictives. Les réponses ne sont pas validées médicalement. En cas de démarrage lent après une période inactive, relancer le préchauffage. Pour revenir au mode hors ligne déterministe, exécuter docker compose up -d --no-deps --wait m2 avec la configuration par défaut. scripts/validate.py utilise également cette configuration.

Si la pile a été démarrée avec `scripts/up.py --ghcr`, ajouter `--ghcr` : `python scripts/ollama.py --ghcr`. Sans cette option, la commande reconstruirait M2 depuis ../medical_knowledge_service_M2, absent d’un poste GHCR. Le retour au mode hors ligne devient `docker compose -f docker-compose.yml -f docker-compose.ghcr.yml up -d --no-deps --wait m2`. La qualification complète sur les images publiées se lance avec `python scripts/validate.py --ghcr`.

- [Architecture et configuration](docs/architecture.md)
- [Procédures de test et dépannage](docs/runbook.md)
- [Déployer Orya sur un serveur (HTTPS, Groq)](docs/deploiement.md)
- [Rapport et preuves](docs/rapport-integration.md)
- [Inventaire initial](docs/inventaire.md)
