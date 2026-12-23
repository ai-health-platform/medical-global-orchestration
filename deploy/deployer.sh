#!/usr/bin/env bash
# Déploie Orya sur un serveur Linux avec Docker : images GHCR, Groq, HTTPS automatique (Caddy).
#   ./deploy/deployer.sh            installe ou relance la plateforme
#   ./deploy/deployer.sh maj        récupère la dernière version (git + images) puis relance
#   ./deploy/deployer.sh planning   régénère le planning fictif de M1 (15 jours à partir d'aujourd'hui)
#   ./deploy/deployer.sh etat       affiche l'état des conteneurs
#   ./deploy/deployer.sh arreter    arrête la plateforme sans supprimer les données
# Données fictives uniquement. Le script n'affiche jamais les secrets de .env.
set -euo pipefail
cd "$(dirname "$0")/.."

export COMPOSE_PROJECT_NAME=orya
export COMPOSE_PATH_SEPARATOR=:
export COMPOSE_FILE=docker-compose.yml:docker-compose.ghcr.yml:docker-compose.groq.yml:docker-compose.deploy.yml

die() { echo "ERREUR : $*" >&2; exit 1; }
secret() { head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
has() { grep -q "^$1=." .env; }

command -v docker >/dev/null || die "Docker n'est pas installé (https://docs.docker.com/engine/install/)."
docker compose version >/dev/null 2>&1 || die "Le plugin docker compose v2 est requis."
docker info >/dev/null 2>&1 || die "Docker ne répond pas : lancez-le ou ajoutez votre utilisateur au groupe docker."

case "${1:-}" in
  etat) docker compose ps; exit 0 ;;
  arreter) docker compose down; exit 0 ;;   # jamais -v : les volumes (rendez-vous, comptes, certificats) sont conservés
  planning) docker compose restart m1; docker compose up -d --wait --wait-timeout 240; exit 0 ;;
  maj) git pull --ff-only ;;
  "") ;;
  *) die "commande inconnue : $1 (maj, planning, etat, arreter)" ;;
esac

# 1. Fichier .env : secrets internes générés une seule fois, jamais affichés.
if [ ! -f .env ]; then
  echo "Création de .env avec des secrets neufs..."
  umask 077
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      TOKEN_*=*|DJANGO_SECRET_*=*|DIAGNOSIS_STATE_SECRET=*|POSTGRES_PASSWORD=*) line="${line%%=*}=$(secret)" ;;
      GHCR_CHANNEL=*) line="GHCR_CHANNEL=main" ;;
    esac
    printf '%s\n' "$line"
  done < .env.example > .env
fi
chmod 600 .env
sed -i 's/\r$//' .env

if ! has ORYA_DOMAIN; then
  read -rp "Nom de domaine de la plateforme (ex. orya.mon-domaine.ma) : " domain
  sed -i '/^ORYA_DOMAIN=/d' .env; printf 'ORYA_DOMAIN=%s\n' "$domain" >> .env
fi
if ! has GROQ_API_KEY; then
  read -rsp "Clé API Groq (saisie masquée) : " key; echo
  [ -n "$key" ] || die "clé Groq vide."
  sed -i '/^GROQ_API_KEY=/d' .env; printf 'GROQ_API_KEY=%s\n' "$key" >> .env
fi

domain="$(grep '^ORYA_DOMAIN=' .env | tail -1 | cut -d= -f2-)"
[[ "$domain" =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)+$ ]] \
  || die "ORYA_DOMAIN invalide dans .env : $domain"
if command -v getent >/dev/null && ! getent ahosts "$domain" >/dev/null; then
  echo "ATTENTION : $domain ne résout encore vers aucune adresse. Créez un enregistrement DNS A vers l'IP de ce serveur ;"
  echo "            Caddy obtiendra le certificat HTTPS dès que le DNS sera propagé."
fi

# 2. Configuration, images et démarrage.
docker compose config -q
# Installation ou relance : seules les images absentes sont téléchargées (des images chargées
# avec docker load suffisent, sans docker login). "maj" retélécharge toutes les images.
policy=missing; [ "${1:-}" = maj ] && policy=always
echo "Téléchargement des images ($policy)..."
if ! docker compose pull --policy "$policy"; then
  echo "Les images d'ai-health-platform sont privées : connectez ce serveur à GHCR puis relancez :" >&2
  echo "  docker login ghcr.io -u <votre-compte-github>   (mot de passe : jeton avec read:packages)" >&2
  exit 1
fi
docker compose up -d --remove-orphans --wait --wait-timeout 300
docker compose ps

# 3. Vérification de bout en bout par HTTPS (le premier certificat peut prendre une minute).
echo "Vérification de https://$domain ..."
for i in $(seq 1 24); do
  if curl -fsS --max-time 10 "https://$domain/api/v1/health" >/dev/null 2>&1; then
    echo "Orya est en ligne : https://$domain/"
    exit 0
  fi
  sleep 5
done
echo "La pile tourne mais https://$domain ne répond pas encore." >&2
echo "Vérifiez le DNS, les ports 80/443 du pare-feu, puis : docker compose logs --tail 50 proxy" >&2
exit 1
