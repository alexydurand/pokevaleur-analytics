# PokéValeur Analytics

Chaque nuit, ce projet archive les prix Cardmarket de tous les produits Pokémon (environ 82 000), en fait une base testée et publie un tableau de bord web qui dit comment évolue le marché.

**État :** étape 2 sur 5, la base. [`collect.py`](collect.py) contrôle les fichiers du jour et les archive en Parquet ; GitHub Actions le lance quatre fois par jour depuis le dépôt privé. [`warehouse/`](warehouse) en fait une base DuckDB testée par dbt, et [`set_names.py`](set_names.py) retrouve le nom des sets.

- [Cahier des charges](docs/cahier-des-charges.md) : but, architecture, règles et étapes.
- Les données sont dans un dépôt privé : ce dépôt ne contient que du code.

## Lancer les tests

Il faut [uv](https://docs.astral.sh/uv/), qui installe aussi Python 3.14 si besoin.

```bash
uv run pytest
```

## Construire la base

Il faut le dépôt privé à côté de celui-ci.

```bash
uv run dbt build --project-dir warehouse --profiles-dir warehouse
```
