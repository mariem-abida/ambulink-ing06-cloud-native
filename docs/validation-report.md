# Validation locale

Dernière validation : **2 décembre 2026**, depuis une copie neuve dans un chemin Windows contenant des espaces, sans `.env`, environnement virtuel ni base existante.

| Contrôle exécuté | Résultat |
| --- | --- |
| Pytest dans l’image Linux, PostgreSQL 17.10 jetable | **39 passed, 1 warning in 1.36s** |
| HTTP, panne réelle, reprise, restart, recréation et restauration | **11 contrôles réussis** |
| Deux builds `--pull --no-cache` | Réussis ; mêmes 20 distributions Python installées |
| `pip check`, images API et tests | `No broken requirements found.` |
| Ruff lint et format | Conformes |
| pip-audit, locks runtime et développement | Aucune vulnérabilité connue signalée |
| Trivy 0.72.0, scanner de secrets hors ligne | Aucun secret détecté |
| Configuration Python sous Linux | Fichier privé `0600`, deuxième exécution sans changement |
| PowerShell 5.1 | Configuration idempotente ; sauvegarde relative au bon endroit, archive `PGDMP` valide |
| PDF de déploiement | Une page A4, empreinte inchangée |

L’avertissement Pytest concerne le transport `httpx` de Starlette TestClient. Les deux images reconstruites ont des empreintes différentes : aucune identité binaire du build n’est revendiquée.

Preuves : [Pytest](evidence/pytest-postgresql.txt), [scénarios HTTP](evidence/stack-validation.txt), [résumé JSON](evidence/stack-validation.json), [Ruff](evidence/ruff.txt), [audit runtime](evidence/dependency-audit.txt), [audit développement](evidence/development-dependency-audit.txt), [secrets](evidence/secret-scan.json), [builds](evidence/build-reproducibility.json), [sécurité effective](evidence/container-security.json).

La [capture Swagger](screenshots/swagger.jpg) provient de l’API démarrée sur le port d’audit `18006`. Le port par défaut reste `8000`. Les journaux Pytest sont fournis en texte, sans capture de terminal reconstituée.

L’[audit de prépublication](pre-publication-audit.md) détaille les corrections et limites. Lors de cette validation locale, aucun run GitHub Actions distant n’avait été exécuté. Les résultats distants courants sont accessibles depuis les [informations de livraison](github-publication.md). Aucun test de charge, déploiement cloud ni mesure de RPO/RTO n’est revendiqué.
