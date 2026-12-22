# Architecture validée en local

```mermaid
flowchart LR
  N[Navigateur] -->|8003| M3
  M3 -->|gateway 8004| M4
  M4 -->|appointments 8001| M1
  M4 -->|knowledge 8002| M2
  M1 -->|storage 5432| DB[(PostgreSQL 16)]
```

Seul M3 publie 127.0.0.1:8003. Les quatre réseaux nommés sur le schéma sont internes. Les sondes sont locales, sans jeton. PostgreSQL précède M1. M4 attend M1 et M2. M3 attend M4. M2 construit son index dans /tmp/medical-index, sans partage de fichiers patients. Chaque instance reçoit sa propre DJANGO_SECRET_KEY_Mn sous le nom DJANGO_SECRET_KEY. Chaque DJANGO_ALLOWED_HOSTS admet le nom Docker du service et la boucle locale.

| Liaison | Hôte, chemin et délai | Variable M5 | Variable cliente | Réception |
|---|---|---|---|---|
| Navigateur vers M3 | localhost:8003/api/v1/messages et /api/v1/conversations, 40 s, après /connexion ou /inscription | M3_DEMO_USERNAME, M3_DEMO_PASSWORD (optionnels) | cookie de session | JSON, 401 sans session |
| M3 vers M4 | M4_BASE_URL=http://m4:8004 puis /v1/orchestrate, M4_TIMEOUT_S=30 | TOKEN_34 | M4_INTERNAL_TOKEN | INTERNAL_TOKEN |
| M4 vers M1 | M1_BASE_URL=http://m1:8001 puis /v1/appointments/requests, M1_TIMEOUT_S=5 | TOKEN_41 | M1_INTERNAL_TOKEN | INTERNAL_TOKEN |
| M4 vers M2 | M2_BASE_URL=http://m2:8002 puis /v1/questions/general ou /v1/diagnosis/steps, M2_GENERAL_TIMEOUT_S=20, M2_DIAGNOSIS_TIMEOUT_S=10 | TOKEN_42 | M2_INTERNAL_TOKEN | INTERNAL_TOKEN |
| M1 vers db | POSTGRES_HOST=db, 5432 | POSTGRES_PASSWORD | POSTGRES_PASSWORD | PostgreSQL |

M3 classe une seule fois le texte libre. unknown ou confiance sous le seuil donne une clarification locale. M4 route appointment vers M1 et general_question ou symptom_question vers M2. M4 rejette unknown en 422. La réponse à une question conserve diagnosis_state dans le navigateur et renvoie cet état opaque avec answer. M2 vérifie la signature avec DIAGNOSIS_STATE_SECRET. Les trois liaisons HTTP internes utilisent X-Internal-Token et X-Request-ID. M4 peut réessayer M2 une fois sur panne, en limitant le délai restant à un budget de 28 s. Aucun réessai M1.

Les contrats de référence sont dans docs/openapi.yaml de chaque service. Les copies contracts/m1 à contracts/m4 sont contrôlées à chaque lancement. Toute évolution validée doit actualiser simultanément la copie correspondante.
