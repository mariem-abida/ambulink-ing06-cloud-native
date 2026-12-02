# AmbuLink ING-06 - Plan de déploiement

**Décision d'architecture | 2 décembre 2026 | Données exclusivement fictives**

## Périmètre livré localement

Docker Compose : une API FastAPI et PostgreSQL 17, réseau privé, volume nommé, dépendance conditionnée à la santé de la base. Seule l'API est publiée sur `127.0.0.1`. `/health` vérifie le processus, `/ready` vérifie la base ; logs sur stdout. Aucune ressource cloud n'est déployée. Authentification, TLS et observabilité avancée restent à réaliser avant production.

## 1. Environnements et livraison

- **Development :** Compose, configuration `.env` ignorée par Git, seed idempotent fictif, tests PostgreSQL isolés.
- **Staging proposé :** environnement séparé, mêmes images et configuration applicative que la production, données fictives, tests fonctionnels, de charge et de restauration avant promotion.
- **Production proposée :** Kubernetes managé multi-zone ; load balancer HTTPS vers une API stateless, PostgreSQL managé privé et haute disponibilité. Ajouter OIDC/RBAC, gestionnaire de secrets, TLS interne et politiques réseau.
- **CI livrée :** lint, tests, construction de l'image via GitHub Actions. **CD proposé :** registre privé, image immuable identifiée par digest, promotion staging puis approbation humaine production ; rolling update contrôlé par readiness. Migrations versionnées séparées, stratégie expand/contract. Rollback vers le digest précédent si erreurs ou latence : conserver un schéma compatible ; le PITR n'est pas le rollback courant.

## 2. Charge et mise à l'échelle proposées

- **Hypothèse à valider :** 600 ambulances × 1 mise à jour/10 s = 60 écritures/s ; +40 lectures/s = 100 requêtes/s en moyenne ; pic ×5 = 500 requêtes/s. L'API livrée gère les statuts, pas un flux de télémétrie. Ces chiffres sont un scénario de dimensionnement, pas des performances mesurées.
- **API :** 2 à 10 pods, HPA CPU cible 60 %, requests CPU/mémoire définies après profilage ; distribution multi-zone. Les sessions restent hors des pods.
- **Base :** pool SQLAlchemy borné 5 connexions +5 de dépassement par pod, soit au plus 100 connexions à 10 pods ; réserver en plus les connexions d'administration et de migration. Introduire PgBouncer si les mesures le nécessitent ; dimensionner PostgreSQL sur CPU, I/O, verrous et pool, pas seulement sur le nombre de véhicules.
- **Validation :** k6 en staging, paliers 100 puis 500 requêtes/s, scénario mixte lecture/écriture, puis endurance 1 h et pic ; objectifs proposés p95 <300 ms et erreurs <1 %. Mesurer saturation, ajuster ressources et budget de connexions, répéter avant chaque palier de capacité. Aucun test de charge n'est revendiqué localement.

## 3. Supervision proposée

- Prometheus collecte métriques applicatives et Kubernetes ; Grafana affiche trafic, latences p50/p95/p99, taux d'erreurs, CPU/mémoire, I/O PostgreSQL et saturation des connexions.
- Centraliser les logs JSON stdout via un collecteur vers Loki ; corréler par identifiant de requête, masquer secrets et limiter la rétention des logs à 14 jours. L'instrumentation métrique et JSON n'est pas livrée localement.
- Alertes initiales : erreur 5xx >1 % ou p95 >300 ms sur 5 min ; readiness absente >1 min ; pool/stockage >80 %, échec de sauvegarde ou retard WAL >5 min. Routage astreinte, runbook : vérifier rollout, dépendances et saturation, puis rollback ou escalade. Calibrer ces seuils avec les mesures staging.

## 4. Sauvegardes et reprise proposées

- PostgreSQL managé : sauvegarde automatique quotidienne et archivage WAL continu pour PITR ; rétention 35 jours, copie hors du domaine de panne principal et accès séparés. Chiffrement TLS en transit et au repos avec KMS ; protéger sauvegardes et clés par des droits minimaux.
- **RPO cible ≤5 min :** limiter la perte d'états récents ; superviser le retard d'archivage. **RTO cible ≤60 min :** rétablir rapidement la gestion de flotte, en incluant restauration, reconnexion et vérification API. Ce sont des objectifs à confirmer par exercice et selon les garanties du fournisseur.
- Chaque mois, restaurer vers une instance isolée à un instant choisi ; vérifier intégrité, comptages et parcours API, mesurer RPO/RTO puis consigner les résultats. Répéter avant changement majeur. Localement : volume persistant et export logique `pg_dump` ; un dump ne fournit pas le PITR et le volume ne constitue pas une sauvegarde.

## Références officielles

- [Docker Compose : ordre de démarrage](https://docs.docker.com/compose/how-tos/startup-order/)
- [Kubernetes : Horizontal Pod Autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- [PostgreSQL 17 : archivage continu et PITR](https://www.postgresql.org/docs/17/continuous-archiving.html)
