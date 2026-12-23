# Déployer Orya sur un serveur

Orya tourne sur un serveur Linux avec Docker, derrière Caddy, qui obtient et renouvelle seul le certificat HTTPS. Seuls les ports 80 et 443 sont ouverts sur Internet. M1, M2, M4 et PostgreSQL restent sur des réseaux Docker internes. M2 utilise Groq. **Données fictives uniquement** : la plateforme reste une démonstration et ne remplace pas un avis médical.

## 1. Ce qu'il faut avant de commencer

| Élément | Détail |
|---|---|
| Serveur | Ubuntu 22.04 ou 24.04 (ou Debian 12), 2 vCPU, 4 Go de RAM recommandés (2 Go minimum), 20 Go de disque |
| Docker | Docker Engine et le plugin `docker compose` v2 : https://docs.docker.com/engine/install/ubuntu/ |
| Domaine | Un enregistrement DNS **A** (et AAAA si IPv6) du domaine vers l'IP publique du serveur |
| Pare-feu | Ports 80/tcp, 443/tcp et 443/udp ouverts (et 22 pour SSH) |
| GitHub | Un jeton GitHub (classic) avec `read:packages` pour les images privées, et l'accès en lecture à ce dépôt |
| Groq | Une clé API Groq (https://console.groq.com/keys) |

## 2. Première installation

Sur le serveur :

```sh
sudo apt-get install -y git curl
git clone https://github.com/ai-health-platform/medical-global-orchestration.git /opt/orya
cd /opt/orya
docker login ghcr.io -u <votre-compte-github>      # mot de passe : le jeton read:packages
./deploy/deployer.sh
```

Au premier lancement, le script :

1. crée `.env` à partir de `.env.example` avec des secrets internes neufs (jetons, clés Django, mot de passe PostgreSQL), lisible seulement par vous (`chmod 600`) ;
2. demande le **nom de domaine** (`ORYA_DOMAIN`) et la **clé Groq** (saisie masquée), puis les inscrit dans `.env` ;
3. télécharge les images `main` depuis GHCR et démarre la pile (projet `orya`) ;
4. vérifie `https://<domaine>/api/v1/health` puis affiche l'adresse de la plateforme.

Le premier certificat arrive en moins d'une minute une fois le DNS propagé. Ouvrez ensuite `https://<domaine>/` : page d'accueil, puis **Créer un compte**, puis le chatbot.

Ne versionnez jamais `.env`. Ne le copiez pas depuis votre PC : le serveur doit avoir ses propres secrets.

### Sans accès à GHCR depuis le serveur

Si `git clone` ou `docker login` sont refusés sur le serveur, copiez le projet et les images depuis un poste qui les possède déjà (PowerShell, clé SSH de la machine). Le script ne télécharge que les images absentes, donc PostgreSQL et Caddy ; il n'a pas besoin de `docker login`.

```powershell
git archive --format=tar.gz -o orya-projet.tar.gz main
docker save ghcr.io/ai-health-platform/medical_appointment_m1:main ghcr.io/ai-health-platform/medical_knowledge_service_m2:main ghcr.io/ai-health-platform/medical-platform-m3:main ghcr.io/ai-health-platform/medical_backend_orchestrator_m4:main -o orya-images.tar
scp -i orya_key.pem orya-projet.tar.gz orya-images.tar azureuser@<ip>:/tmp/
ssh -i orya_key.pem azureuser@<ip> "tar -xzf /tmp/orya-projet.tar.gz -C /opt/orya && docker load -i /tmp/orya-images.tar && rm /tmp/orya-*"
```

Pour une mise à jour, refaites ces commandes puis `./deploy/deployer.sh` (sans `maj`).

## 3. Exploitation

| Besoin | Commande (depuis `/opt/orya`) |
|---|---|
| Mettre à jour (après une fusion dans main) | `./deploy/deployer.sh maj` |
| État des conteneurs | `./deploy/deployer.sh etat` |
| Journaux | `docker compose -p orya logs --tail 50 m3` (ou `proxy`, `m4`, `m2`, `m1`) |
| Arrêter sans perdre les données | `./deploy/deployer.sh arreter` |
| Relancer | `./deploy/deployer.sh` |

Les conteneurs redémarrent seuls après un plantage ou un redémarrage du serveur (`restart: unless-stopped`, si Docker est activé au démarrage : `sudo systemctl enable docker`).

**Planning fictif de M1.** Au démarrage, M1 génère 15 jours de créneaux fictifs à partir du jour courant. Pour que le formulaire de rendez-vous propose toujours des créneaux, régénérez le planning une fois par semaine, par exemple avec `crontab -e` :

```
0 4 * * 1 cd /opt/orya && ./deploy/deployer.sh planning >> /var/log/orya-planning.log 2>&1
```

**Données conservées.** Les volumes Docker `orya_medical-data` (rendez-vous), `orya_m3-accounts` (comptes et conversations) et `orya_caddy-data` (certificats) survivent aux arrêts et aux mises à jour. N'utilisez jamais `docker compose down -v` ni `docker volume rm` sur ces volumes.

### Déploiement automatique (GitHub Actions)

Une fois configuré, chaque fusion dans `main` arrive seule sur le serveur, sans commande :

- **M3** (interface, chatbot) : après les tests, la CI de M3 envoie l'image testée au serveur (`docker save | ssh`), qui relance la plateforme.
- **M5** (compose, Caddy, scripts) : le workflow `Déploiement Orya` envoie la configuration (`git archive | ssh`) ; `.env` n'est jamais modifié.

Aucun jeton GHCR n'est nécessaire sur le serveur. La CI se connecte avec une clé SSH dédiée, limitée par une commande forcée : elle ne peut lancer que `deploy/recevoir-ci.sh` (actions `image` ou `config`), qui n'accepte que des images `ghcr.io/ai-health-platform/*:main`.

Mise en place (une seule fois) :

1. Créer une clé dédiée sans phrase secrète : `ssh-keygen -t ed25519 -N "" -C orya-ci -f orya-ci`.
2. Sur le serveur, ajouter à `~/.ssh/authorized_keys` la ligne
   `command="/opt/orya/deploy/recevoir-ci.sh",restrict <contenu de orya-ci.pub>`.
3. Dans les dépôts `medical-platform-M3` et `medical-global-orchestration`, créer les secrets Actions
   `ORYA_HOST` (`azureuser@<ip>`), `ORYA_KNOWN_HOSTS` (sortie de `ssh-keyscan -t ed25519 <ip>`, vérifiée) et `ORYA_SSH_KEY` (contenu de `orya-ci`), puis supprimer le fichier `orya-ci` local.

Pour révoquer l'accès de la CI : retirer la ligne `orya-ci` de `authorized_keys`. Sans ces secrets, les workflows ignorent simplement l'étape de déploiement. Les images M1, M2 et M4 se mettent toujours à jour à la main (transfert `docker save` ci-dessus).

## 4. Sécurité appliquée

- HTTPS obligatoire : Caddy redirige HTTP vers HTTPS (308) et M3 envoie HSTS. Les cookies de session et CSRF sont `Secure`, `HttpOnly` pour la session, `SameSite=Lax`.
- Seul `CSRF_TRUSTED_ORIGINS=https://<domaine>` est accepté pour l'inscription, la connexion et l'API. `DJANGO_ALLOWED_HOSTS` est limité au domaine et aux noms internes.
- M3 n'est plus publié directement : seul le proxy écoute sur 80 et 443. Les autres services sont sur des réseaux `internal`. Seul M2 sort vers `api.groq.com`.
- Les questions du chatbot partent chez Groq : **données fictives uniquement**, aucune donnée de santé réelle.

## 5. Dépannage

| Symptôme | Vérification |
|---|---|
| `docker compose pull` refusé | `docker login ghcr.io` avec un jeton `read:packages` d'un compte membre de l'organisation |
| Le certificat n'arrive pas | `dig +short <domaine>` doit donner l'IP du serveur. Ports 80 et 443 ouverts. Voir `docker compose -p orya logs proxy` |
| Erreur de certificat ou page vide | Ouvrez la plateforme par son domaine exact (`ORYA_DOMAIN` dans `.env`), pas par l’IP du serveur |
| 403 à l'inscription | L'adresse doit être exactement `https://<domaine>` (pas l'IP, pas un autre sous-domaine) |
| Réponses générales en repli | Clé Groq invalide ou quota atteint : `docker compose -p orya logs --tail 50 m2` |
| Aucun créneau libre | `./deploy/deployer.sh planning` |

Pour changer de domaine, modifiez `ORYA_DOMAIN` dans `.env` puis relancez `./deploy/deployer.sh`.
