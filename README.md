# Orya — assistant de santé multi-services

Orya est un chatbot de santé en français. Le patient écrit sa demande en quelques mots, et la plateforme la comprend puis l'oriente vers le bon service :

- **prendre un rendez-vous** sur un vrai créneau libre ;
- **décrire des symptômes** et répondre à quelques questions (oui / non / je ne sais pas) pour obtenir des pistes ;
- **poser une question de santé générale** (prévention, définition…) ;
- ou simplement **discuter** (« Bonjour », « Je suis malade »…) : l'assistant répond poliment et demande ce dont le patient a besoin.

Ce dépôt (M5) assemble les quatre services de la plateforme avec Docker Compose, contient les contrats d'API, les tests d'intégration et les scripts de déploiement.

> **Démonstration universitaire, données fictives uniquement.** Orya ne pose aucun diagnostic et ne remplace pas un avis médical. Ne saisissez jamais de données de santé réelles.

Démonstration en ligne : https://orya-pfa.southafricanorth.cloudapp.azure.com/

## Architecture

```mermaid
flowchart LR
  N[Navigateur] -->|HTTPS 443| P[Caddy]
  P --> M3[M3 · Site et chatbot]
  M3 -->|compréhension du message| G[(Groq)]
  M3 --> M4[M4 · Orchestrateur]
  M4 --> M1[M1 · Rendez-vous]
  M4 --> M2[M2 · Connaissances et symptômes]
  M2 -->|rédaction des réponses| G
  M1 --> DB[(PostgreSQL 16)]
```

| Module | Dépôt | Rôle |
|---|---|---|
| M1 | `medical_appointment_M1` | Médecins, planning fictif et réservation des créneaux (PostgreSQL) |
| M2 | `medical_knowledge_service_M2` | Réponses aux questions générales (recherche dans une base de connaissances, rédaction par le modèle) et parcours de symptômes avec détection des urgences |
| M3 | `medical-platform-M3` | Site Django : page d'accueil, comptes, historique des conversations, chatbot et compréhension de l'intention |
| M4 | `medical_backend_orchestrator_M4` | Reçoit la demande classée par M3 et l'envoie à M1 ou M2, avec délais, réessai et contrôle des jetons internes |
| M5 | ce dépôt | Docker Compose, contrats, tests d'intégration, déploiement HTTPS et déploiement continu |

Seul le proxy est accessible depuis Internet (ports 80 et 443). Les autres services sont sur des réseaux Docker internes et s'authentifient entre eux avec un jeton par liaison (`X-Internal-Token`). Le détail des liaisons, variables et délais est dans [docs/architecture.md](docs/architecture.md).

## Parcours d'un message

1. **M3 comprend la demande.** Un modèle (Groq, `openai/gpt-oss-20b` par défaut) choisit parmi : rendez-vous, symptômes, question générale, discussion, ou demande incompréhensible. Il reçoit aussi les quatre derniers échanges, pour comprendre « oui » ou « plutôt un rendez-vous ».
2. **Une discussion reste dans M3.** Le modèle écrit une réponse courte et polie qui oriente le patient. M3 la vérifie : une réponse trop longue ou qui contient du contenu médical (diagnostic, médicament, dose…) est remplacée par un message fixe. Une simple salutation reçoit la présentation fixe, sans appel au modèle.
3. **Les autres demandes passent par M4**, qui les envoie à M1 (rendez-vous) ou à M2 (question générale, symptômes).
4. **Les protections passent avant le modèle.** Une douleur thoracique part toujours au parcours de symptômes de M2, qui gère l'urgence. Une demande d'annulation ou de modification de rendez-vous reçoit un message fixe. Si Groq est indisponible (quota, délai), M3 revient à une classification par mots-clés au lieu d'afficher une erreur.

## Démarrer en local

Prérequis : Docker Desktop (ou Docker Engine) avec Compose récent, Python 3.12.

### Avec les images publiées (recommandé)

Seul ce dépôt est nécessaire. Après `docker login ghcr.io` avec un jeton `read:packages` :

```sh
python scripts/up.py --ghcr
```

### Depuis les sources

Il faut un accès Git aux quatre dépôts privés. Le script clone les services manquants à côté de ce dossier :

```sh
python scripts/up.py
```

Sous Windows, utilisez `py -3.12 scripts/up.py`.

Dans les deux cas, le script :
- crée un fichier `.env` local avec des secrets neufs s'il manque ;
- vérifie les contrats ;
- démarre la pile et contrôle la santé de chaque service.

Ouvrez ensuite http://127.0.0.1:8003/, puis créez un compte fictif.

Par défaut, la pile locale fonctionne **sans Internet**, avec des doublures déterministes (mots-clés pour l'intention, réponses fixes pour M2). Deux options branchent un vrai modèle :

| Option | Commande | Effet |
|---|---|---|
| Groq | ajouter `GROQ_API_KEY=...` dans `.env`, puis démarrer avec `COMPOSE_FILE=docker-compose.yml;docker-compose.ghcr.yml;docker-compose.groq.yml` (séparateur `:` hors Windows) | M3 comprend les messages et M2 rédige ses réponses avec Groq |
| Ollama local | `python scripts/ollama.py` (ajouter `--ghcr` si la pile vient de GHCR) | M2 rédige ses réponses avec `llama3.1` sur le PC |

Plus de détails : [docs/ghcr.md](docs/ghcr.md) pour les versions d'images et le dépannage.

## Tests

| Commande | Ce qui est vérifié |
|---|---|
| `python scripts/check_consistency.py` | Contrats, hôtes, secrets distincts, ports, délais et réseaux |
| `python scripts/smoke.py` | Santé des cinq services et une question générale |
| `python e2e/scenarios.py` | Réservation, concurrence sur un même créneau et autres parcours |
| `python e2e/faults.py` | Jetons, erreurs, et arrêts de M1 puis M2 avec retour à la normale |
| `python scripts/newman.py` | Collection Postman (`postman/`) dans le réseau de M4 |
| `python scripts/privacy.py` | Recherche de données sensibles dans les sources, images et journaux |
| `python scripts/validate.py` | Tout ce qui précède à la suite (`--ghcr` pour les images publiées) |

N'exécutez ces scripts que sur une pile locale de test : `faults.py` et `validate.py` arrêtent volontairement des conteneurs. La CI GitHub (`.github/workflows/integration.yml`) rejoue ces contrôles à chaque pull request. Chaque service a en plus ses propres tests dans son dépôt.

## Déploiement

La démonstration tourne sur une machine virtuelle Azure (Ubuntu) avec Docker. Caddy y obtient et renouvelle seul le certificat HTTPS.

- **Première installation et exploitation :** `./deploy/deployer.sh` installe la plateforme. Ses actions `maj`, `etat`, `arreter` et `planning` servent ensuite à l'exploiter. Tout est dans [docs/deploiement.md](docs/deploiement.md).
- **Déploiement continu :** chaque fusion dans `main` de M3 ou de M5 arrive seule sur le serveur en une minute environ. La CI se connecte avec une clé SSH dédiée, qui ne peut lancer que `deploy/recevoir-ci.sh`. Ce script n'accepte que les images `ghcr.io/ai-health-platform/*:main` et ne touche jamais au `.env` du serveur. Les images M1, M2 et M4 se mettent à jour à la main.

## Sécurité et données

- HTTPS obligatoire (redirection et HSTS). Cookies `Secure`, session `HttpOnly`, `SameSite=Lax`. Origine CSRF limitée au domaine.
- Les secrets ne sont jamais versionnés : chaque poste et le serveur ont leur propre `.env`.
- Les comptes et conversations de M3 sont dans le volume `m3-accounts`, les rendez-vous dans `medical-data`. N'utilisez jamais `docker compose down -v` ni `docker volume rm` : ces commandes effacent les données.
- Avec l'option Groq, les messages partent chez Groq : **données fictives uniquement**.

## Contenu du dépôt

| Chemin | Contenu |
|---|---|
| `docker-compose.yml` | Pile complète construite depuis les sources |
| `docker-compose.ghcr.yml`, `.groq.yml`, `.ollama.yml`, `.sim.yml` | Surcharges : images publiées, Groq, Ollama, simulateurs |
| `contracts/m1` à `contracts/m4` | Copies des contrats OpenAPI, contrôlées à chaque lancement |
| `scripts/`, `e2e/`, `postman/` | Démarrage et tests d'intégration |
| `deploy/` | Caddyfile, `deployer.sh` (serveur), `recevoir-ci.sh` (déploiement continu) |
| `docs/` | Documentation détaillée et rapports de test |

## Documentation

- [Architecture et configuration](docs/architecture.md)
- [Déployer sur un serveur](docs/deploiement.md)
- [Images GHCR](docs/ghcr.md)
- [Procédures de test et dépannage](docs/runbook.md)
- [Rapport d'intégration et preuves](docs/rapport-integration.md)
- [Inventaire initial](docs/inventaire.md)
