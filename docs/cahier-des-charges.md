# PokéValeur Analytics : cahier des charges

Version du 22/12/2026, validée, complétée le 23/12/2026 (page Qualité, règle 4, étape 2, faits mesurés pour la collecte) et le 24/12/2026 (noms des sets, tendance à 0). Les chiffres marqués ✓ ont été vérifiés le 22/12.

## 1. But

Archiver chaque nuit les prix Cardmarket de tous les produits Pokémon, en faire une base propre et testée, et publier un tableau de bord web qui dit comment évolue le marché.

- **Pour moi :** suivre le marché sur mon iPhone et mon Mac.
- **Pour mon portfolio de data engineer :** montrer une chaîne de données complète, fiable et automatique.

## 2. Questions auxquelles le site répond

| Page | Question |
| --- | --- |
| Marché | Le marché monte-t-il ? Les cartes ou le scellé ? |
| Sets | Quels sets montent ou baissent, et depuis quand ? |
| Qualité | La collecte a-t-elle marché cette nuit ? Combien de prix sont suspects, et dans quels sets ? |
| Ma collection | Est-ce que je fais mieux que le marché ? |

## 3. Périmètre

**Dans la V1 :** la collecte, la base, les indicateurs, les quatre pages, une analyse écrite de 3 à 5 conclusions.

**Après la V1 :** une page Power BI d'exploration, construite par moi sur PC.

**Hors projet :** prévisions, alertes, autres jeux de cartes, comptes utilisateurs, modification de PokéValeur.

## 4. Les données

| Source | Contenu | À savoir |
| --- | --- | --- |
| Cardmarket, fichier des prix | 81 950 produits par jour ✓ | Un fichier vers 01 h 45 UTC, mais pas toutes les nuits. Aucun historique : un jour non archivé est perdu |
| Cardmarket, catalogues | 76 636 cartes et 5 316 scellés ✓ | Donne le numéro du set, pas son nom. Mis à jour vers 09 h 42 UTC le 22/12, donc après les prix |
| TCGdex | Nom des sets en français, sinon en anglais | Relie un set à son numéro Cardmarket par ses cartes. Nomme 175 des 805 sets Cardmarket, soit 32 % des produits (mesuré le 24/12) ; les autres sont surtout japonais et chinois |
| Sauvegarde de PokéValeur | Ma collection | Étape 5 seulement |

- Les cartes ont des moyennes sur 1, 7 et 30 jours. **Le scellé n'en a aucune** ✓ : son évolution ne viendra que de mon archive.
- **Une tendance à 0 veut dire « pas de prix » :** la base la remplace par du vide. C'est le cas des 3 086 cartes qui n'ont qu'un prix holo (mesuré le 23/12).
- Une carte FR et sa version EN ont le même prix chez Cardmarket. L'état des cartes n'est pas pris en compte.
- **Cardmarket ne publie pas tous les jours :** 11 jours jamais vus sur 40 dans l'historique de PokéValeur, du 13/11 au 22/12/2026, semaine et week-end (une seule lecture par jour, donc à confirmer). Un jour absent n'est jamais inventé.

## 5. Architecture

```text
Cardmarket, TCGdex
   -> collecte (Python, 4 lancements par jour)
   -> archive brute : un fichier Parquet par jour et par fichier Cardmarket, jamais modifié
   -> base DuckDB, reconstruite par dbt : tables propres, puis indicateurs
   -> petits fichiers JSON d'indicateurs
   -> site web
```

| Rôle | Outil | Pourquoi |
| --- | --- | --- |
| Collecte | Python, avec uv | Déjà pratiqué, langage courant en data engineering |
| Stockage | Fichiers Parquet | 1,8 Mo par jour, mesuré le 22/12 : 1,1 pour les prix, 0,7 pour les catalogues. Trop de lignes pour l'offre gratuite de Supabase : 30 millions par an |
| Base et SQL | DuckDB et dbt | Gratuits, open source ; dbt teste et documente chaque table |
| Automatisation | GitHub Actions | Gratuit, déjà utilisé dans PokéValeur. Ses lancements partent avec 6 à 22 h de retard, d'où 4 lancements par jour |
| Site | Vite, TypeScript, Chart.js sur Cloudflare Pages | Déjà utilisés dans PokéValeur |

**Deux dépôts GitHub :** le code est public, pour les recruteurs ; les données et la tâche de nuit sont dans un dépôt privé. Le dépôt public ne contient donc ni donnée brute ni secret.

## 6. Règles

1. **0 €**, aucun service qui demande une carte bancaire.
2. **L'archive brute ne se modifie jamais.** Tout le reste peut être reconstruit à partir d'elle.
3. **Relancer la tâche le même jour ne crée aucun doublon.**
4. **Un fichier anormal est refusé :** format changé, ou nombre de produits qui varie de plus de 10 %. Le site garde alors les chiffres précédents et je reçois un e-mail. Le fichier refusé est mis de côté dans le dépôt privé, jamais lu par la base : je décide ensuite de le récupérer ou non.
5. **Chaque indicateur a une définition écrite et un test** avant d'être affiché.
6. **Aucune IA dans la tâche de nuit :** uniquement du code testé.
7. **Rien de brut en public :** seulement des indicateurs calculés, la source citée, aucune image de carte. Pour ma collection, seulement ma performance en % : aucun montant, prix d'achat ni liste d'objets.
8. **J'écris le SQL des indicateurs**, Claude le relit et l'explique. Claude écrit le reste.
9. Aucune protection anti-robot contournée, aucun secret dans le dépôt.

## 7. Étapes

Une étape à la fois, validée par moi avant la suivante. Seule exception : l'étape 2 peut commencer pendant les 7 nuits de l'étape 1. Chaque outil de Claude Code arrive quand il devient utile.

| Étape | Contenu | Terminée quand | Outil que j'apprends |
| --- | --- | --- | --- |
| 0. Préparation | Les deux dépôts, un `CLAUDE.md` de 30 lignes au plus | Un premier test passe sur GitHub | `CLAUDE.md`, permissions |
| 1. Collecte | L'archive de chaque nuit, avec ses contrôles | 7 nuits de suite, chacune archivée ou son absence expliquée | Hook qui lance les tests, `/goal` |
| 2. Base | Tables des produits, des sets, des dates et des prix | Tests dbt au vert ; sets sans nom listés | MCP DuckDB en lecture seule |
| 3. Indicateurs | Indice du marché, variation des sets, prix suspects | Chaque chiffre recalculé à la main sur un exemple | Commande `/nouvelle-metrique`, sous-agent relecteur |
| 4. Site | Pages Marché, Sets et Qualité, publiées chaque nuit | Les chiffres du site sont ceux de la base ; lisible à 360 px | Vérification dans le navigateur |
| 5. Finitions | Page Ma collection, analyse écrite, README | Un inconnu comprend le projet en 2 minutes | Plugin qui regroupe mes outils |

L'étape 1 passe avant tout le reste, car chaque jour sans archive est perdu.

## 8. À trancher

1. **Conditions d'utilisation de Cardmarket :** je dois les lire avant de rendre le site public. Leur annonce dit que les fichiers sont ouverts à tous, sans parler de republication.
2. **Indice du marché :** à définir à l'étape 3. Piste : la variation médiane d'un même panier de produits entre deux dates, sans les prix suspects.
