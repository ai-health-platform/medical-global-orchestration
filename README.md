# Intégration locale de la plateforme médicale

Démonstration universitaire sur données fictives. Python 3.12, Git authentifié sur les quatre dépôts privés et Docker Compose récent avec prise en charge de !override sont nécessaires. Depuis ce dossier, exécuter

```sh
python scripts/up.py
```

Sous Windows, utiliser `py -3.12 scripts/up.py`. Le script crée un fichier .env local s’il manque, clone les services absents à côté de M5, vérifie les références et les contrats, construit les conteneurs et contrôle leur santé. Ouvrir [Santé Assistant](http://127.0.0.1:8003/). Aucun autre port de la pile n’est publié.

Pour tout relancer, y compris les arrêts temporaires de M1 et M2 et la réservation fictive, exécuter **uniquement sur cette pile locale de test**

```sh
python scripts/validate.py
```

La pile reste active à la fin. Ne pas utiliser avec des données personnelles. Le classificateur et le générateur utilisent des doublures locales déterministes. La plateforme ne donne aucun avis médical validé.

- [Architecture et configuration](docs/architecture.md)
- [Procédures de test et dépannage](docs/runbook.md)
- [Rapport et preuves](docs/rapport-integration.md)
- [Inventaire initial](docs/inventaire.md)
