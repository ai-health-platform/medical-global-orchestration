# Exploitation de la démonstration

## Clones et références

Utiliser cinq dossiers frères. Les quatre noms exacts sont dans scripts/check_consistency.py. scripts/up.py lit M1_REF à M4_REF dans .env ou dans l’environnement et clone uniquement les dossiers absents. Compose construit les dossiers locaux. Un clone existant doit être sur la bonne branche. Le script n’écrase aucun changement local et ne fait pas de pull automatique. Après mise à jour distante, vérifier git status, puis utiliser git pull --ff-only sur une branche propre. Après fusion des PR de services, régler M2_REF, M3_REF, M4_REF sur main dans .env et .env.example et basculer les clones. Sans variable, la référence par défaut est main.

## Contrôles indépendants

Depuis M5, utiliser python suivi du chemin du script. Ne pas exécuter avec les assertions Python désactivées.

| Script | But |
|---|---|
| scripts/check_consistency.py | Valider contrats, hôtes, secrets distincts, ports, délais et réseaux après création de .env |
| scripts/smoke.py | Vérifier cinq sondes puis envoyer la question générale |
| e2e/scenarios.py | Réserver, rejouer et vérifier la concurrence de créneau, puis contrôler les autres parcours et journaux |
| e2e/faults.py | Vérifier les ports, jetons et erreurs. Les conteneurs M1 et M2 sont arrêtés à tour de rôle puis restaurés |
| scripts/newman.py | Lancer la collection avec Newman 6 dans le réseau de M4, sans exposer les ports privés |
| scripts/privacy.py | Rechercher des motifs sensibles dans les sources, fichiers applicatifs des images, métadonnées et journaux |

Dans Postman sur l’hôte, importer les deux fichiers de postman/ et utiliser M3 ou Parcours. Les dossiers internes nécessitent le réseau privé et vérifient les refus d’accès. Le script Newman exécute l’ensemble. Les requêtes de diagnostic exploitent la variable d’état de la réponse précédente.

Pour vérifier le classeur M1, installer requirements-test.txt dans un environnement isolé, configurer PostgreSQL de test et les variables de la CI M1 puis, depuis M1, exécuter `python ../medical-global-orchestration/scripts/fixture.py ../ref.xlsx`. Renseigner M1_REFERENCE_XLSX avec le chemin absolu du fichier, puis lancer `python manage.py test --noinput`. Le script part de make_sample_excel pour 15 jours et adapte la répartition à 681 réservations fictives sur 2160 lignes. La commande ne lit aucun classeur utilisateur. Dans les autres services, installer requirements.txt puis lancer python manage.py test avec les variables de leur CI.

## Dépannage

- Si 8003 est occupé, identifier l’application avec docker compose ps et libérer ce port avant la relance. Ne pas publier les autres ports.
- Pour inspecter une sonde, utiliser docker compose ps puis docker compose logs --tail 30 suivi du service. Corréler les événements par X-Request-ID. Ne pas publier de sortie brute contenant des variables ou des messages.
- Pour une 401, vérifier les trois correspondances du tableau de configuration sans imprimer les valeurs. Pour une 503, vérifier la santé de M1 et M2. Une 504 signale un délai dépassé. Une 502 impose de comparer la réponse au contrat côté producteur.
- Si une interruption laisse une dépendance arrêtée, lancer docker compose up -d --wait. Pour arrêter la pile, docker compose down conserve les données. Ne pas supprimer le volume. Pour un jeu neuf, arrêter la pile et choisir un COMPOSE_PROJECT_NAME distinct.
- Si un ancien calendrier n’est plus à jour, recréer le conteneur M1 sur la base fictive de test. M1 réimporte le planning lors du démarrage. La base ne doit jamais être une base de production.
- La CI exige une autorisation de lecture des quatre dépôts privés via MEDICAL_REPOS_READ dans GitHub Actions. Utiliser uniquement la lecture des contenus. Aucune valeur n’est inscrite dans ce dépôt.

## Simulateurs

Arrêter la pile réelle avec docker compose stop m3 avant d’utiliser le même port dans un projet distinct.

```sh
docker compose -p medical-simulation -f docker-compose.yml -f docker-compose.sim.yml up -d --build --wait
docker compose -p medical-simulation -f docker-compose.yml -f docker-compose.sim.yml down
docker compose start m3
```

Ces simulateurs servent au transport. Les tests fonctionnels complets nécessitent les services réels.
