# ambulink-ing06-cloud-native

Test technique PFE **AmbuLink ING-06 — plateforme cloud-native pour 500+ ambulances**. Une API de flotte fictive avec FastAPI, SQLAlchemy et PostgreSQL, accompagnée de tests et d’une CI. Les deux livrables demandés sont le **[Docker Compose](docker-compose.yml)** et le **[plan de déploiement PDF d’une page](docs/deployment-plan.pdf)**.

[![CI](https://github.com/mariem-abida/ambulink-ing06-cloud-native/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mariem-abida/ambulink-ing06-cloud-native/actions/workflows/ci.yml)

**Données exclusivement fictives.** La pile locale sert à démontrer le fonctionnement ; l’architecture cloud et les hypothèses de charge figurent dans le plan, sans déploiement cloud réel.

## Démarrer et consulter l’API

Prérequis : Docker Desktop en mode Linux containers, Docker Compose ≥ 2.20 et accès réseau pour les images. Exécuter depuis la racine du projet.

**Windows / PowerShell 5.1+** :

```powershell
.\scripts\configure.ps1
docker compose up --build -d --wait
docker compose exec -T api python -m app.seed
Invoke-RestMethod http://127.0.0.1:8000/ready
```

**Linux**, avec Python 3.11+ :

```sh
python3 scripts/configure.py
docker compose up --build -d --wait
docker compose exec -T api python -m app.seed
curl --fail http://127.0.0.1:8000/ready
```

Les scripts de configuration copient `.env.example` uniquement si nécessaire, génèrent deux mots de passe locaux distincts sans les afficher et préservent une configuration existante. `.env` reste ignoré par Git et Docker ; le script Python le crée avec des permissions `0600` sous Linux. Le seed est idempotent et conserve les statuts déjà modifiés.

Ouvrir **[Swagger UI](http://127.0.0.1:8000/docs)** pour essayer les endpoints ; le [contrat OpenAPI](http://127.0.0.1:8000/openapi.json) est disponible en JSON. En cas de difficulté : `docker compose ps` et `docker compose logs --tail 100 api db`.

![Capture réelle de Swagger UI avec les six endpoints de l’API](docs/screenshots/swagger.jpg)

*Capture de l’installation locale auditée sur le port `18006`, avec données exclusivement fictives. Le port par défaut du projet reste `8000`.*

Validation locale du **2 décembre 2026** : **39 tests réussis et 11 contrôles d’intégration**. Le [journal Pytest réel](docs/evidence/pytest-postgresql.txt) conserve aussi un avertissement de dépréciation ; les preuves et limites sont détaillées dans l’[audit de prépublication](docs/pre-publication-audit.md).

## Architecture et choix

```mermaid
flowchart LR
    Client["Swagger / client HTTP"] -->|"127.0.0.1:8000<br/>frontend : bridge"| API["FastAPI + Pydantic<br/>SQLAlchemy / psycopg"]
    API -->|"backend : internal=true"| DB["PostgreSQL 17<br/>aucun port publié"]
    DB --> Volume[("Volume nommé pgdata")]
```

- FastAPI/Pydantic valident les entrées et génèrent OpenAPI ; SQLAlchemy gère les transactions et un pool borné de connexions.
- Compose attend une base saine. L’API rejoint `frontend` et `backend` ; PostgreSQL rejoint uniquement le réseau interne `backend`.
- Image API non-root, système de fichiers en lecture seule, capabilities retirées ; images fixées par digest, dépendances Python par versions et hashes.
- Rôle applicatif PostgreSQL sans droits d’administration ; le secret du rôle `postgres` est réservé au service DB. La création initiale du schéma avec `create_all` reste adaptée à cette démonstration.

## Configuration

| Variable | Usage |
| --- | --- |
| `DB_NAME` / `DB_USER` | `ambulink` par défaut ; base et rôle applicatif |
| `DB_PASSWORD` | Mot de passe applicatif généré localement |
| `DB_ADMIN_PASSWORD` | Mot de passe administrateur distinct, jamais transmis à l’API |
| `API_PORT` | `8000` par défaut, publié uniquement sur `127.0.0.1` |
| `DB_HOST` / `DB_PORT` | Fixés à `db:5432` dans Compose, sans port DB sur l’hôte |
| `DATABASE_URL` | Surcharge PostgreSQL pour les tests ou un autre environnement |

Changer `API_PORT` si le port est occupé, puis adapter les URL. Modifier `.env` ne change pas les identifiants d’une base déjà initialisée : prévoir une rotation SQL contrôlée.

## Contrat REST

Une ambulance contient un UUID, un code véhicule unique, une ville, un statut et les dates UTC `created_at` / `updated_at`. Statuts : `AVAILABLE` (défaut), `ON_MISSION`, `MAINTENANCE`.

| Méthode et chemin | Réponse |
| --- | --- |
| `GET /health` | `200` : processus actif, sans requête DB |
| `GET /ready` | `200` si la DB répond, sinon `503` |
| `GET /ambulances?offset=0&limit=20` | `items`, `total`, `offset`, `limit` ; limite de 1 à 100 |
| `GET /ambulances/{id}` | `200` ou `404` |
| `POST /ambulances` | `201` avec en-tête `Location` ; doublon `409` |
| `PATCH /ambulances/{id}/status` | `200` ou `404` |

Exemple PowerShell, après démarrage :

```powershell
$body = @{ vehicle_code = 'DEMO-EXAMPLE-001'; city = 'Ville Fictive' } | ConvertTo-Json
$a = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ambulances `
    -ContentType 'application/json' -Body $body
Invoke-RestMethod "http://127.0.0.1:8000/ambulances/$($a.id)"
Invoke-RestMethod -Method Patch -Uri "http://127.0.0.1:8000/ambulances/$($a.id)/status" `
    -ContentType 'application/json' -Body '{"status":"ON_MISSION"}'
```

Le code est nettoyé et normalisé en majuscules : 3–32 lettres ASCII, chiffres ou tirets, sans tiret initial. La ville comporte 2–80 caractères. Les champs inconnus, UUID mal formés et valeurs invalides renvoient `422` ; un UUID absent renvoie `404`. Les erreurs DB renvoient `503` sans détails SQL sensibles. Rejouer la création avec le même code produit volontairement un `409`.

## Vérifier les tests et la persistance

Tests Pytest sur une **vraie base PostgreSQL éphémère** :

```powershell
docker compose -p ambulink-ing06-tests -f docker-compose.test.yml up --build --abort-on-container-exit --exit-code-from tests
docker compose -p ambulink-ing06-tests -f docker-compose.test.yml down -v --remove-orphans
```

Lire le résultat et le code de sortie de la première commande avant le nettoyage. Couverture : sondes, création, lecture/pagination, statuts, validation, absences, doublons et seed idempotent.

Validation HTTP complète, panne DB, redémarrage, persistance après `down`/`up` et sauvegarde/restauration (Python 3.11+) :

```powershell
python scripts/verify_stack.py
```

Le script crée un projet Compose aléatoire avec configuration temporaire et port libre. Il supprime uniquement ses ressources jetables, sans modifier la pile de démonstration.

Qualité et audit des dépendances, avec Python 3.13 comme dans la CI :

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-dev.txt
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe -m pip_audit --no-deps --disable-pip --require-hashes -r requirements.txt
```

La [CI GitHub Actions](.github/workflows/ci.yml) reprend ces contrôles et l’intégration Docker. Les résultats réellement obtenus sont consignés dans l’**[audit de prépublication](docs/pre-publication-audit.md)** ; une validation locale ne constitue pas un run GitHub Actions.

Pour modifier les dépendances, éditer les fichiers `.in`, puis régénérer les locks avec l’outil de développement optionnel [uv](https://docs.astral.sh/uv/pip/compile/) ; la contrainte maintient l’alignement entre les dépendances de production et de test :

```sh
uv pip compile --python-version 3.13 --generate-hashes requirements.in -o requirements.txt
uv pip compile --python-version 3.13 --generate-hashes --constraint requirements.txt requirements-dev.in -o requirements-dev.txt
```

Rejouer ensuite les contrôles et tests.

## Sauvegarder et arrêter

Le volume nommé `pgdata` conserve les données après redémarrage ou recréation des conteneurs. Une sauvegarde distincte protège contre sa perte :

```powershell
.\scripts\backup.ps1 -OutputPath .\backups\ambulink.dump
docker compose down
```

Le script utilise `pg_dump` au format custom puis `docker compose cp`, sans redirection binaire PowerShell. `verify_stack.py` teste la restauration uniquement dans sa base jetable. Reprendre avec `docker compose up --build -d --wait`. **`docker compose down -v` efface volontairement les données de cette pile.**

## Limites et livraison

L’API locale n’a ni authentification, TLS, limitation de débit, haute disponibilité ni migrations versionnées. Elle gère des véhicules et statuts fictifs, sans télémétrie ni données médicales. Elle ne doit pas être exposée comme un service de production.

Le [plan d’une page](docs/deployment-plan.pdf) propose les environnements, CI/CD et rollback, API stateless, load balancer, Kubernetes/HPA, PostgreSQL managé/pooling, supervision et sauvegardes/PITR. Les charges pour 500+ ambulances et les objectifs de reprise sont des hypothèses à valider, pas des performances mesurées.

Le [dépôt public](https://github.com/mariem-abida/ambulink-ing06-cloud-native) constitue la livraison principale. Les [informations de livraison](docs/github-publication.md) donnent les métadonnées et les liens de vérification ; les [résultats CI courants](https://github.com/mariem-abida/ambulink-ing06-cloud-native/actions/workflows/ci.yml) sont consultables sur GitHub. Le dossier fonctionne aussi localement sans compte GitHub.
