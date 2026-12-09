# Journal des modifications — UrbanAlert

Ce dossier garde la trace de **toutes les modifications** apportées au projet,
pour que chaque membre du binôme sache ce qui a changé, pourquoi, et ce qu'il
doit faire de son côté après un `git pull`.

## Règles

- Une fiche par session de travail, nommée `AAAA-MM-JJ_sujet.md`.
- Chaque fiche indique : la branche, les commits, ce qui a changé et pourquoi,
  **les actions à faire après le pull**, et ce qui reste à faire.
- On ajoute la fiche dans le même push que les modifications.

## Index

| Date | Fiche | Branche | Résumé |
|---|---|---|---|
| 2026-12-09 | [Correctifs de l'audit : sécurité, bugs, design](2026-12-09_correctifs-audit.md) | `correctifs-critiques` | XSS, secrets, PDF privés, rôles, CSRF, brute-force, anti-spam, journal de modération, pagination, CSP, librairies locales, design mobile, 36 tests |
| 2026-12-09 | [Règles de la base de données (section 1 de l'audit)](2026-12-09_regles-base-de-donnees.md) | `correctifs-critiques` | Workflow des statuts, GPS limité à Conakry, pas d'auto-vote, priorités, corbeille, date de modification, index en double, nettoyage des données, utilisateur PostgreSQL dédié, 52 tests |
| 2026-12-09 | [Fusion, nettoyage des données et du code](2026-12-09_nettoyage.md) | `nettoyage-code-inutile` | PR #2 fusionnée, compte en double supprimé, auto-votes supprimés, photo compressée, fichiers et code inutiles supprimés |
