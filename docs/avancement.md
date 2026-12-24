# Avancement

30 lignes au plus : on remplace, on n'empile pas. Le passé est dans l'historique Git.

## Où on en est (24/12/2026)

| Étape | État |
| --- | --- |
| 0. Préparation | Validée le 23/12/2026 |
| 1. Collecte | En ligne, premier lancement automatique réussi le 23/12. Observation du 23/12 au 29/12, à valider au plus tôt le 30/12 |
| 2. Base | Construite le 24/12, 18 tests dbt au vert sur la vraie archive. À valider |
| 3 à 5 | À venir |

**Prochaine action :** je valide l'étape 2 : comparer 3 produits avec Cardmarket, lire `sets_without_name`, voir les tests passer sur GitHub.

## À ne pas oublier

- **Fin de l'étape 1 :** `git pull` dans le dépôt privé, puis lire `log/runs.csv`. Un jour absent est expliqué si des lancements ont eu lieu ce jour-là sans trouver de nouveau fichier. Confirmer aussi que l'e-mail d'échec de GitHub arrive bien.
- **Étape 3 :** `sealed` regroupe tout ce qui n'est pas une carte, donc aussi 700 pièces et 28 lots : utiliser `category` pour les écarter.
- **Étape 4 :** la page Sets n'affiche que les sets nommés ; lancer `set_names.py` automatiquement.
- **Avant l'étape 4 :** je lis les conditions d'utilisation de Cardmarket, et on garde un seul plugin de design.

## Pièges connus

- Les catalogues paraissent après les prix : un produit tout neuf peut rester sans nom pendant un jour.
- Sur mon Mac, `collect.py`, `set_names.py` et l'installation de `dbt-oss` demandent `SSL_CERT_FILE=/etc/ssl/cert.pem` devant la commande.
- Un nom TCGdex va au seul set Cardmarket principal : ses variantes et decks de championnat restent sans nom.
- Le paquet `dbt` est propriétaire : garder `dbt-oss`.
