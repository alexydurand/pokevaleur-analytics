# PokéValeur Analytics

Chaque nuit, ce projet archive les prix Cardmarket de tous les produits Pokémon (environ 82 000), en fait une base testée et publie un tableau de bord web qui dit comment évolue le marché.

**État :** étape 0 sur 5, préparation. La collecte arrive à l'étape 1.

- [Cahier des charges](docs/cahier-des-charges.md) : but, architecture, règles et étapes.
- Les données sont dans un dépôt privé : ce dépôt ne contient que du code.

## Lancer les tests

Il faut [uv](https://docs.astral.sh/uv/), qui installe aussi Python 3.14 si besoin.

```bash
uv run pytest
```
