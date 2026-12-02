# Pre-publication audit - AmbuLink ING-06

> Instantané historique établi avant le commit et la publication. Les mentions « sans commit », « sans remote » et les cases ouvertes ci-dessous décrivent cet état antérieur. L’état de livraison courant est référencé dans [github-publication.md](github-publication.md).

**READY FOR PUBLICATION pour la démonstration locale, sous réserve de l’autorisation de publier.** Audit du 2 décembre 2026. L’API n’a pas été redéveloppée : ses six fichiers Python sont identiques à ceux de la réalisation validée. Dépôt local `ambulink-ing06-cloud-native`, branche `main`, index préparé pour revue ; aucun commit, remote, push, PR ni dépôt distant créé.

## Conformité exacte au sujet officiel

| Exigence officielle | Conclusion |
| --- | --- |
| Compose pour une API simple et une base | Conforme : deux services, construction et démarrage exécutés depuis une copie propre |
| Plan de déploiement sur une page | Conforme : `docs/deployment-plan.pdf`, exactement une page A4, inchangé |
| Environnements, échelle, supervision, sauvegardes | Conforme : quatre rubriques, CI/CD/rollback, hypothèses, tests de charge, alertes, PITR et objectifs de reprise |
| Données exclusivement fictives | Conforme : véhicules DEMO/FIC/CHECK, villes fictives ; aucune donnée de patient ni position réelle |
| Remise par GitHub public ou PDF unique | Dépôt local prêt ; remise GitHub à finaliser après autorisation explicite |
| Clarté et proportion | README de démarrage rapide ; Compose et plan d’une page en tête ; aucune fonction métier ajoutée |

Les six endpoints détaillés, tests, durcissement et CI répondent aux exigences complémentaires de la mission utilisateur. La publication effective n’est pas présentée comme réalisée. Le dossier PDF complet antérieur reste facultatif, conservé à part et exclu du dépôt principal.

## Audit technique

**Compose et Dockerfile :** API UID/GID `10001:10001`, lecture seule, tmpfs, capacités retirées, `no-new-privileges`, logs bornés, sondes et restart `unless-stopped`. PostgreSQL sur réseau interne et volume nommé, aucun port hôte publié. L’API rejoint un second réseau pour publier seulement `127.0.0.1`. Démarrage conditionné à PostgreSQL sain ; disponibilité aussi vérifiée pendant une panne réelle. Images fixées par digest, paquets exacts avec hashes ; aucun `.env` copié dans l’image.

**API et PostgreSQL :** validation Pydantic, UUID, pagination bornée et tri stable, unicité garantie en base, trois statuts contrôlés, dates UTC. Réponses 200/201/404/409/422/503 testées ; détails SQL non divulgués au client. Transactions courtes, pool 5+5, timeouts et reconnexion. Seed idempotent et non destructif. Compte applicatif sans administration du cluster, administrateur séparé ; secret administrateur absent de l’API. Le rôle applicatif reste propriétaire de son schéma pour cette démonstration.

**Scripts :** configuration PowerShell/Python idempotente, mots de passe aléatoires sans affichage. Dump custom et transfert binaire par Docker. Validation dans un projet aléatoire avec env temporaire et fichier Compose explicite ; restauration destructive uniquement dans sa propre base jetable.

**GitHub Actions :** jobs qualité/audit et PostgreSQL/construction/persistance. Permissions `contents: read`, `persist-credentials: false`, nettoyage `if: always()`. Actions fixées aux commits officiels de [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) et [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0). YAML et SHA contrôlés ; Node 24 compatible avec les runners hébergés récents. Aucun workflow distant exécuté.

## Corrections appliquées

| Constat | Correction et preuve |
| --- | --- |
| Chemin personnel Windows dans deux en-têtes de locks | Chemin supprimé, instructions génériques ; versions et hashes inchangés |
| Héritage possible de `COMPOSE_FILE` dans le validateur | `-f` explicite ; 11 contrôles réussis avec `COMPOSE_FILE` volontairement invalide |
| Chemin relatif du dump résolu via le répertoire .NET | API de résolution PowerShell ; essai réel sous 5.1 après changement de dossier, chemin avec espaces |
| Configuration Linux peu directe | Script Python standard ; création neuve en mode `0600`, deuxième exécution sans changement |
| Tags d’actions GitHub mobiles | SHA officiels fixés et token checkout non persisté |
| Dump hors du dossier backups potentiellement publiable | Exclusions `.dump`, `.backup`, `.bak`, `.tmp` dans Git et Docker, règles contrôlées |
| Documentation longue | README raccourci, quickstart Windows/Linux, capture Swagger réelle et liens vers preuves/publication |
| Namespace Compose partagé avec la réalisation antérieure | Nom aligné sur `ambulink-ing06-cloud-native` pour isoler les volumes ; démarrage sans `-p` revérifié |

## Secrets, données personnelles et fichiers publiables

Copie de publication préparée sans `.env`, venv, sauvegardes, caches ni fichiers de travail. `.env.example` contient uniquement des placeholders et reste nécessaire. Le mot de passe de la base Pytest est une fixture explicitement fictive, sur réseau non publié et base éphémère.

Contrôles : Trivy 0.72.0 hors ligne sur sources en lecture seule, revue manuelle des variables, détection des chemins personnels et comparaison avec les mots de passe locaux connus. Aucun secret détecté ; chemins personnels retirés des en-têtes et exclus des preuves. Métadonnées PDF génériques ; capture Swagger limitée à l’application fictive. La liste exhaustive destinée à GitHub est [github-files.txt](github-files.txt). `.git/` et le PDF complet facultatif en sont exclus.

## Portabilité et installation propre

Python/shell/YAML sont en LF et UTF-8 sans BOM. `.gitattributes` impose LF ; PDF/JPEG sont binaires. L’index est contrôlé avec `git ls-files --eol`. Le script PostgreSQL est lisible en mode Git `100644` : l’entrypoint officiel source aussi les `.sh` non exécutables, comme vérifié par l’initialisation des volumes neufs.

Windows PowerShell 5.1 : configuration idempotente et sauvegarde relative au bon endroit, en-tête `PGDMP` valide. Linux/Python 3.13 : sources montées en lecture seule, syntaxe Python et `sh -n`, configuration neuve, idempotence et permissions `0600` vérifiées. Les tests API tournent en conteneurs Linux. Le workflow utilise Python standard et Docker Compose sur `ubuntu-latest` ; le runner GitHub distant reste à contrôler après publication.

La copie d’installation propre se trouvait dans un nouveau dossier Windows avec espaces, sans `.env`, venv ou données. Les conteneurs, réseaux, identifiants, bases et volumes de validation étaient neufs et isolés. Le moteur Docker existant et les autres projets ont été préservés ; aucun nettoyage global.

## Résultats réellement exécutés

| Vérification | Résultat |
| --- | --- |
| Deux builds `--pull --no-cache --target production` | Succès, mêmes 20 distributions Python installées, pip compris |
| Deux digests interrogés sur Docker Hub | Disponibles ; manifestes multi-architecture, linux/amd64 contrôlé |
| `pip check` dans images API et tests | Aucun conflit de dépendances |
| Pytest avec PostgreSQL 17.10 jetable | **39 passed, 1 warning in 1.36s**, code 0 |
| `python scripts/verify_stack.py` | **11 contrôles réussis**, code 0 : HTTP, panne, reprise, restart, down/up, dump/restauration |
| Ruff lint et format | Conformes |
| pip-audit runtime et développement | Aucune vulnérabilité connue signalée dans les deux locks |
| Trivy scanner de secrets | 0 résultat |
| Démarrage, seed, Swagger | API saine, trois lignes fictives, capture réelle dans le navigateur |
| Plan de déploiement | 1 page A4 ; SHA-256 `09a70c4f5a955ad0a50198bd71c12f027637bb5429f611346d05f4e29d20d985` inchangé |

Les empreintes des deux images reconstruites diffèrent : les dépendances sont reproductibles, aucune identité binaire n’est garantie. Le seul avertissement Pytest concerne la dépréciation du transport `httpx` du TestClient. Les [preuves](validation-report.md) sont des sorties enregistrées et constats vérifiés, pas des mesures de capacité.

## Risques et limitations

- Démonstration locale sans authentification, TLS, rate limiting, HA ni migrations ; ne pas l’exposer en production en l’état.
- Premier run GitHub Actions à contrôler après publication. ARM64 et macOS non exécutés.
- Aucune mesure de charge, RPO ou RTO : 600 ambulances, 100/500 req/s et objectifs du plan restent des hypothèses.
- Builds non certifiés identiques octet pour octet ; accès aux registres nécessaire. pip-audit n’est pas une certification des composants système de l’image.
- Si Docker devient indisponible ou un processus est tué brutalement, le nettoyage `finally` peut rester incomplet ; ne pas utiliser un prune global.

## Checklist READY FOR PUBLICATION

- [x] Compose et plan d’une page immédiatement accessibles.
- [x] API inchangée ; installation propre, PostgreSQL, persistance et restauration validés.
- [x] Images/paquets fixés ; digests publics et deux builds sans cache contrôlés.
- [x] Secrets et données personnelles audités ; exclusions et liste des fichiers contrôlées.
- [x] PowerShell 5.1/Linux, LF/BOM et permissions vérifiés.
- [x] CI examinée et actions fixées aux SHA ; aucune réussite distante inventée.
- [x] README, capture réelle et journaux disponibles.
- [x] Dépôt local `main`, index prêt, sans commit ni remote.
- [x] Description, topics et [commandes de publication](github-publication.md) fournis.
- [ ] Autorisation explicite du commit et de la publication.
- [ ] Dépôt distant créé, push effectué et premier run GitHub Actions contrôlé.

Les deux dernières cases restent volontairement ouvertes ; ces opérations ne sont pas autorisées dans cette phase.
