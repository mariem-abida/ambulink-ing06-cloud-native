# Livraison GitHub

La publication du dépôt public et du commit initial a été explicitement autorisée par l’utilisateur. Les éléments de l’audit de prépublication restent un instantané historique ; les liens ci-dessous permettent de vérifier l’état courant.

## Dépôt et contrôles

- **Dépôt public :** [mariem-abida/ambulink-ing06-cloud-native](https://github.com/mariem-abida/ambulink-ing06-cloud-native)
- **Branche :** `main`
- **Workflow :** [Quality and PostgreSQL integration](https://github.com/mariem-abida/ambulink-ing06-cloud-native/actions/workflows/ci.yml)
- **Historique :** [commits de main](https://github.com/mariem-abida/ambulink-ing06-cloud-native/commits/main)
- **Livrables officiels :** [Docker Compose](../docker-compose.yml) et [plan de déploiement PDF d’une page](deployment-plan.pdf)

Un run doit être associé au SHA livré et ses deux jobs `quality` et `integration` doivent réussir avant d’annoncer READY FOR SUBMISSION. Le badge du README reflète le statut GitHub ; les résultats de la [validation locale](validation-report.md) ne sont pas présentés comme une exécution distante.

## Métadonnées demandées

**Nom :** `ambulink-ing06-cloud-native`

**Visibilité :** publique

**Description :**

Cloud-native ambulance fleet API — FastAPI, PostgreSQL, Docker Compose, automated testing and scalable deployment plan. AmbuLink ING-06 PFE technical assessment.

**Topics :** `docker-compose`, `fastapi`, `postgresql`, `cloud-native`, `devops`, `ci-cd`, `kubernetes`, `python`, `disaster-recovery`, `github-actions`.

**Message du commit initial :** `feat: deliver AmbuLink ING-06 cloud-native technical assessment`

## Périmètre publié

Les [43 fichiers de livraison](github-files.txt) comprennent les sources, tests, scripts, CI et documentation. `.env.example` contient uniquement des placeholders ; les identifiants Pytest sont explicitement fictifs. Aucun `.env`, secret local, dump, cache ou fichier temporaire n’est inclus. Le dossier PDF complet de la réalisation reste facultatif, hors dépôt ; seul le plan d’une page est publié.

Aucune ressource cloud n’est déployée et aucun message n’est envoyé au recruteur. La candidature et son envoi restent à la charge de l’utilisateur.
