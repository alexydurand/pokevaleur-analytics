# PokéValeur Analytics

Archive chaque nuit les prix Cardmarket des produits Pokémon, en fait une base testée et publie un tableau de bord web.

Le cahier des charges fait foi. En cas de doute ou de contradiction, pose la question avant de coder.

@docs/cahier-des-charges.md
@docs/avancement.md : où on en est. Mets-le à jour à chaque étape validée ou décision prise.

## Façon de travailler

- Une étape à la fois : plan détaillé, mon accord, code, ma validation. Seule exception : l'étape 2 peut commencer pendant les 7 nuits d'observation de l'étape 1.
- **J'écris le SQL des indicateurs.** Explique, donne des indices, relis ; n'écris la requête que si je la demande.
- Je crée les comptes et je saisis les secrets moi-même : donne-moi les étapes clic par clic, puis attends.
- Nouvelle dépendance : gratuite, open source, justifiée en une ligne, avec mon accord.
- Avant de coder contre Cardmarket ou TCGdex, vérifie le format réel du jour, jamais de mémoire.
- Commits petits, messages en anglais, seulement quand je le demande.

## Règles

- Ce dépôt est public : aucune donnée Cardmarket, aucun montant de ma collection, aucun secret. Les tests utilisent des données inventées.
- Les données vivent dans le dépôt privé, à côté : `../PokeValeurAnalytics-data`. On ajoute des jours à l'archive, on ne modifie ni ne supprime jamais un jour existant.
- Un fichier refusé par les contrôles est mis de côté dans le dépôt privé, jamais jeté, jamais lu par la base.
- Code, noms et commentaires en anglais ; interface et documentation en français.
- Fais simple : rien qui ne soit pas dans la V1.

## Commandes

- `uv run pytest` : tests (un hook les lance aussi après chaque modification) ; `uv run dbt build --project-dir warehouse --profiles-dir warehouse` : reconstruit et teste la base
- `collect.py` tourne sur GitHub, dans le dépôt privé : Actions > Collect
