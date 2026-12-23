#!/usr/bin/env bash
# Point d'entrée unique de la clé SSH de la CI GitHub (commande forcée dans authorized_keys) :
#   command="/opt/orya/deploy/recevoir-ci.sh",restrict ssh-ed25519 AAAA... orya-ci
# La CI ne peut lancer que ces deux actions, en envoyant les données sur l'entrée standard :
#   image   archive "docker save | gzip" d'une ou plusieurs images ghcr.io/ai-health-platform/*:main
#   config  archive "git archive | gzip" du dépôt d'orchestration (M5) ; .env n'est jamais touché
# puis relance la plateforme avec deployer.sh. Tout le script est lu avant d'agir (fonction main),
# il peut donc être remplacé sans risque par l'action "config".
set -euo pipefail

main() {
  local racine; racine="$(cd "$(dirname "$0")/.." && pwd)"
  exec 9>"/tmp/orya-ci.lock"
  flock -w 1200 9 || { echo "ERREUR : un autre déploiement est en cours." >&2; exit 1; }

  case "${SSH_ORIGINAL_COMMAND:-}" in
    image)
      local sortie nom
      sortie="$(gunzip | docker load)"
      echo "$sortie"
      while read -r nom; do
        if [[ ! "$nom" =~ ^ghcr\.io/ai-health-platform/[a-z0-9._-]+:main$ ]]; then
          docker image rm "$nom" >/dev/null 2>&1 || true
          echo "ERREUR : image refusée ($nom)." >&2; exit 1
        fi
      done < <(sed -n 's/^Loaded image: //p' <<<"$sortie")
      ;;
    config)
      local tmp; tmp="$(mktemp -d)"
      trap 'rm -rf "$tmp"' EXIT
      gunzip | tar -x -C "$tmp"
      [ -f "$tmp/deploy/deployer.sh" ] || { echo "ERREUR : archive de configuration invalide." >&2; exit 1; }
      rm -f "$tmp/.env"
      cp -a "$tmp/." "$racine/"
      ;;
    *) echo "ERREUR : action inconnue (image, config)." >&2; exit 1 ;;
  esac

  "$racine/deploy/deployer.sh" < /dev/null
  docker image prune -f >/dev/null
}

main "$@"; exit $?
