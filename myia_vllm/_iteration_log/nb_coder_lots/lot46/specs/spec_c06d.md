[SPEC-DRAFT] Compression-06d-Predire-TroisSens : portage Rust (jumeau, une crate : `num-rational`)

Grain: portage-rust/Informatique -- lane myia-ai-01:vllm
Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Rust.ipynb`

Parent : #__LOT__

## Objet

Jumeau Rust de la page « Prédire, en trois sens » : sur une **classe finie de programmes périodiques** (les 22 motifs de longueur 1 à 4 sur `{0, 1}` dont la période est minimale), le **mélange borné** (le poids a priori d'un programme est `2^-|s|`, normalisé), la **distribution sur les k signes suivants**, et le **recensement des collisions** : 30 histoires de longueur au plus 4, 16 distributions distinctes à `k = 1`, 30 à `k = 24`, et des collisions à `L = 8` qui ne portent que sur les signes les plus anciens. Mesuré : **aucun** aléa, **aucun** disque, **aucun** réseau, **aucune** horloge, **aucun** solveur, **aucune** figure. Vingt-trois cellules, dont **sept** de code ; **trois cellules d'exercice** (14, 16, 18).

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Python.ipynb` (23 cellules ; code : 3, 4, 7, 10, 14, 16, 18 ; blob `0dd0f3e84e2e`, dernier commit `8847f33880`, 01/01)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; **une seule dépendance** : `:dep num-rational = "0.4"`, écrite une seule fois, en tête de la cellule 3. La crate standard n'a pas de type rationnel exact ; `Ratio<i64>` suffit (les dénominateurs des fractions imprimées vont jusqu'à 24, les poids jusqu'à 48). Aucune autre crate, aucun pont Python.
- Le dossier `SciencesCalcul/Informatique/Compression/` porte un `README.md` dont la ligne 138 (prose) nomme la page.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `# Classe finie de programmes periodiques : motif de longueur 1 a 4, a periode minimale.` | données et calcul | la classe des 22 motifs **recalculée** (période minimale, énumération, tri), les scores `2^-|s|`, leur somme, les poids normalisés, les trois lignes imprimées ; l'assertion de somme des poids |
| 4 | `# Melange borne : probabilite du prochain signe 1, apres l'histoire h.` | calcul et impression | `melange(h)` — probabilite du prochain signe `1` après l'histoire `h` ; le tableau des 30 histoires de longueur 1 à 4 (30 lignes imprimées) |
| 7 | `# Distribution sur les k prochains bits (les etats suivants) a partir de l'etat courant x.` | calcul et impression | `distribution_etat_suivant(x, k)` ; les cinq états `00`, `01`, `000`, `101`, `110` |
| 10 | `# Nombre de distributions distinctes sur les k prochains signes, selon la` | calcul et impression | `distribution_k(h, k)`, `histoires_engendrees(max_longueur)`, le nombre de distributions distinctes, le tableau des trois lignes (`L = 4, 5, 8`), les groupes de collisions et leur suffixe commun ; les assertions |
| 14 | `# Exercice 1 : predire le tableau de la section 3 pour L = 5 puis L = 8,` | ébauche d'exercice | le commentaire et la phrase imprimée ; **aucun** calcul inventé |
| 16 | `# Exercice 2 : proposer une paire d'histoires de longueurs differentes et` | ébauche d'exercice | `h1`, `h2` (deux options sans valeur) ; la branche **n'est pas prise** et la cellule n'imprime rien (la source n'imprime rien non plus) |
| 18 | `# Exercice 3 : distribution sur les 2 bits suivants pour x = "101".` | ébauche d'exercice | `x = "101"` et les deux lignes imprimées |

Les seize cellules markdown sont reprises telles quelles, à trois exceptions documentées (« Prose »).

## Les règles, mesurées

**Les rationnels.** La source calcule en `Fraction` exact ; le jumeau en `Ratio<i64>`. Deux formes imprimées, distinctes, et **mesurées à l'octet** :

- une fraction **seule** s'écrit `11/24`, `4/13`, `1/9` ; quand le dénominateur vaut 1, la forme est `0` ou `1` (jamais `0/1`) — c'est l'affichage `str` de la source ;
- une fraction **dans un dictionnaire** s'écrit `Fraction(8, 13)`, `Fraction(1, 1)` : c'est la forme `repr` de la source, dénominateur toujours présent. Elle est reconstruite par une fonction de mise en forme dédiée (`format!("'{}': Fraction({}, {})", cle, numerateur, denominateur)`), et non par l'affichage du type.

**Les collections.** La liste des motifs s'imprime `['0', '0001', '001', …]` (guillemets simples, `, `, crochets) ; un dictionnaire s'imprime `{'00': Fraction(8, 13), '01': Fraction(1, 13), …}`, **clés triées** comme la source (qui trie explicitement) ; un alignement à droite par `{:>4}` pour l'histoire `h` et `{:>3}` pour l'état `x`.

**Le tableau de la section 3.** Chaque ligne est `  {L} ({n} histoires)` puis **seize espaces** puis `| `, les compteurs séparés par ` | `. Le nombre d'espaces a été extrait de la source par script, pas à l'œil.

**Aucun flottant n'est imprimé** dans cette page : tout est exact, en rationnels ou en entiers. Aucune règle d'arrondi à reproduire, aucune tolérance à declaring.

**La classe finie n'est pas recopiée.** Les 22 motifs sont **reconstruits** comme la source le fait (longueur 1 à 4, période minimale, tri) ; 17 des 22 ne sont pas des littéraux du code, et les 5 autres sont les états d'exercice des cellules 7, 10 et 18 (mesuré par le script de comparaison des données : 137 valeurs comparées, aucun écart).

**L'ordre et l'algorithme.** Le jumeau reproduit l'algorithme de la source : mêmes Compatibles (comparaison bit à bit du motif répété), même normalisation par le total des poids compatibles, même accumulation des probabilities par clé de distribution, même tri final des clés, même ordre d'insertion des groupes de collisions. Une table de hachage ne garderait pas l'ordre ; les distributions sont donc des listes triées par clé.

**Un écart d'API, documenté.** La source déclare `distribution_etat_suivant(x: str, k: int = 2)` ; Rust n'a pas d'argument par défaut : le jumeau prend `k` explicitement et l'appelle avec `2` partout où la source l'omet. Le nom et l'ordre des paramètres sont ceux de la source.

## Amorce du spécifieur — EXÉCUTÉE le 01/01 sur le siège ai-01

Amorce écrite et exécutée **avant** que la page parte au codeur, sous le noyau `rust` (evcxr), dans un noyau neuf, avec la crate `num-rational` 0.4 (compilée : 11,3 s pour la première cellule, les suivantes 0,6 à 1,0 s).

**Résultat : les sept cellules de code comparées sont identiques, caractère par caractère, aux sorties commitées de la source** (comparaison faite sur le flux imprimé de chaque cellule) :

| Cellule source | Rust contre Python | Caractères | Lignes | Durée |
|---|---|---|---|---|
| 3 | IDENTIQUE | 293 / 293 | 3 | 11,3 s (compilation de la crate) |
| 4 | IDENTIQUE | 1184 / 1184 | 30 | 0,8 s |
| 7 | IDENTIQUE | 603 / 603 | 5 | 0,9 s |
| 10 | IDENTIQUE | 658 / 658 | 11 | 1,0 s |
| 14 | IDENTIQUE | 23 / 23 | 1 | 0,6 s |
| 16 | IDENTIQUE (vide) | 0 / 0 | 0 | 0,8 s |
| 18 | IDENTIQUE | 90 / 90 | 2 | 0,8 s |

Sept cellules sur sept, 2 652 caractères, 16,4 s au total. **Données recopiées comparées à la source exécutée, par script : 137 valeurs, aucun écart** (22 motifs, la somme des scores, la somme des poids, les 30 mélanges, les 5 et 2 distributions, les trois lignes de tableau avec leurs compteurs, l'état et la distribution de la cellule 18) ; **aucune des 22 fractions imprimées n'est un littéral du code**.

Ce que cela **prouve**, et qui n'était pas mesuré :

1. la page se porte avec **une seule crate** : la classe finie, le mélange et les collisions tiennent dans le noyau, en 1,0 s pour la cellule la plus longue ;
2. les deux formes d'écriture d'une fraction sont **différentes** (`11/24` seul, `Fraction(11, 24)` dans un dictionnaire) et se reproduisent exactement ;
3. la cellule d'exercice 16 **n'imprime rien** des deux côtés (la branche des options vides n'est pas prise) : une ébauche qui n'imprime rien est un état valide du carnet ;
4. l'espace de la ligne de tableau (seize espaces) est un fait de la source, pas une approximation : il est reproduit au caractère près.

## Le contrôle du coordinateur — EXÉCUTÉ le 01/01

**Changer une entrée du carnet Python ET du portage, et vérifier que les deux sorties bougent de la même façon.**

L'entrée désignée par cette spec est **la liste des longueurs maximales `L` du tableau de la section 3, dans la cellule 10 : `(4, 5, 8)` devient `(4, 5, 6)`** (en Python : `for max_longueur in (4, 5, 8):` ; en Rust : `for max_longueur in [4usize, 5, 8] {`). C'est l'entrée que l'exercice 1 de la cellule 14 demande de prédire, et celle qui change le nombre d'histoires et les compteurs.

**Contrôle exécuté le 01/01 sur le siège ai-01**, la source Python rejouée dans un noyau neuf, le portage dans un noyau `rust` neuf :

- la cellule 10 **bouge des deux côtés**, et la sortie changée est **identique à l'octet** des deux côtés (657 / 657 caractères) ;
- la troisième ligne du tableau devient, des deux côtés :

```
  6 (72 histoires)                | 16 | 24 | 28 | 36 | 42
```

- les **six autres cellules ne bougent pas** et restent identiques à l'octet (293, 1184, 603, 23, 0 et 90 caractères) ;
- **toutes les assertions de la page restent vraies** des deux côtés : elles ne dépendent que de `L = 4`, inchangé ;
- accord du mouvement et des sorties : **7 / 7 cellules portées**.

## Acceptation

- **Structure.** Mêmes cellules que la source, mêmes indices, mêmes types (le portage n'ajoute ni ne retire de cellule). Les fonctions gardent le nom de la source et l'ordre de ses paramètres : `periode_minimale`, `melange`, `distribution_etat_suivant`, `distribution_k`, `histoires_engendrees`, plus le nombre de distributions distinctes — et chacune reste dans la cellule dont le texte l'explique.
- **Une seule dépendance**, `:dep num-rational = "0.4"`, en tête de la cellule 3 et nulle part ailleurs. La crate `num-rational` est épinglée (`"0.4"`) : pas de version flottante.
- **Aucune constante recopiée d'une sortie Python.** Les 22 motifs, les poids, les 30 mélanges, les distributions et les compteurs sont des **SORTIES** : calculés par les algorithmes de la source. Les seules données recopiées de la source sont les **états d'exercice** (`"00"`, `"01"`, `"000"`, `"101"`, `"110"`, `"001"`, `"011"`), les bornes (`range(1, 5)`, la liste des `k`, la liste des `L`) et les chaînes imprimées — toutes comparées à la source **par script** avant la livraison.
- **Seconde voie.** Les assertions de la page restent des assertions **capables d'échouer** :
  - la somme des poids normalisés vaut 1 (propriété de la normalisation, vraie quels que soient les motifs) ;
  - le nombre d'histoires de longueur au plus 4 et le nombre de distributions distinctes à `k = 24` sont égaux à **une constante nommée et documentée** (`const HISTOIRES_L4: usize = 30;`, avec le commentaire qui dit pourquoi : mesuré sur la classe de la page) — **jamais un littéral figé dans l'assertion** ; c'est la forme qui a répondu au refus du lot 43 (cellule 4 : « l'assertion fige `SEEDS` à `[0, 1, 7, 42, 99]` ») ;
  - le suffixe commun d'un groupe confondu n'est jamais vide.
  Aucune assertion ne compare une expression à elle-même ; aucune ne reproduit un nombre imprimé.
- **Prose.** Les seize cellules markdown sont reprises **intégralement**, à trois exceptions documentées :
  1. la **cellule 19** de la source porte la phrase « *Pas de jumeau C# ni Rust : le carnet est un témoin fini, en Python, n'utilise que la bibliothèque standard.* » — elle devient fausse dès qu'un jumeau Rust existe. Dans la **source** : « *Pas de jumeau C# : le carnet est un témoin fini, en Python, n'utilise que la bibliothèque standard. Son jumeau Rust : [Compression-06d-Predire-TroisSens-Rust](Compression-06d-Predire-TroisSens-Rust.ipynb).* » ; dans le **jumeau** : « *Pas de jumeau C# : le carnet est un témoin fini, en Rust, n'utilise que la bibliothèque standard et la crate `num-rational`. Son jumeau Python : [Compression-06d-Predire-TroisSens-Python](Compression-06d-Predire-TroisSens-Python.ipynb).* » ;
  2. dans le `README.md` du dossier, la ligne 138 (prose) se termine par « Le carnet est un témoin fini, en Python, bibliothèque standard seule, **sans jumeau C# ni Rust**. » — le lien de la page reçoit ` · [jumeau Rust](Compression-06d-Predire-TroisSens-Rust.ipynb)` (forme mesurée sur la ligne du 06c dans le même README : `[page](…-Python.ipynb) · [jumeau Rust](…-Rust.ipynb) · [jumeau C#](…)`, le lien Rust se place **entre** le lien de la page et le lien C#) et la phrase devient « … bibliothèque standard seule, **sans jumeau C#**. » (le README décrit la page source, qui reste en Python).
  3. la **cellule 13** (énoncé d'exercice) : la source demande « Que devient la borne `None` de la section 1 » ; le **jumeau** l'écrit « la borne `Option::None` » (énoncé en Rust, où `None` est la variante d'`Option` ; la cellule 5, elle, garde `None` tel quel, comme la source). Le reste de la cellule 13 est repris mot pour mot. La ligne du **noyau**, à la fin de la cellule 0, n'est **pas** une exception : les deux carnets gardent la ligne de la source, « **Noyau** : `python3` » — le kernelspec d'exécution du jumeau (`rust`) est une métadonnée du carnet, pas une ligne de prose.
  Toute autre ligne est reprise **mot pour mot** : en particulier « Les deux ne se réduisent pas l'un à l'autre dans ce qui suit. » reste « Les deux » dans le jumeau comme dans la source.
  Aucune autre reformulation ; aucune API Python dans la prose ni dans un commentaire.
- **Registre des jumeaux Rust (règle du coordinateur du 30/12).** La PR de livraison crée la **fiche de paire** qui déclare ce carnet par la clé `rust:` — `python scripts/notebook_tools/rust_twin_registry.py write --rust MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Rust.ipynb --note "<phrase mesurée>"` (mesuré : **aucune** fiche de paire n'existe pour cette page) — puis l'**attestation de parité** première main (`scripts/notebook_tools/check_twin_parity.py --update --pair "<nom>" --by <lane>`), **après** le commit du carnet (l'outil compare au blob de HEAD), puis l'entrée `rust_conformance.d/compression-06d-predire-trois-sens.yaml` avec **une mesure par cellule comparée** (sept). Sans fiche, la garde est rouge.
- **Lien entrant.** La ligne de navigation de la cellule markdown 0 de la **source** — `**Navigation** : [Index de la série](README.md) | [Compression-06c — Le prior universel, calculé](Compression-06c-Prior-Universel-Melange-Bayesien-Python.ipynb) | [Compression-12 — AIXI, induction de Solomonoff](Compression-12-AIXI-Induction-Solomonoff-Python.ipynb) | [Probas-03 — Cohérence et pari hollandais](../../../Probas/Fondations/Probas-03-Coherence-Pari-Hollandais-Python.ipynb) | [Hub Information et calcul](../README.md)` — reçoit le lien du jumeau à la fin de la ligne : ` | [jumeau Rust](Compression-06d-Predire-TroisSens-Rust.ipynb)` (forme mesurée sur la source du 06c, même dossier : `… | [jumeau C#](…) | [jumeau Rust](…)`). La cellule markdown 0 du **jumeau** reprend celle de la source, navigation comprise, en remplaçant le lien du jumeau Rust par celui du jumeau Python — cette page n'a pas de jumeau C# : `… | [Hub Information et calcul](../README.md) | [jumeau Python](Compression-06d-Predire-TroisSens-Python.ipynb)` (forme mesurée sur `Compression-06c-Prior-Universel-Melange-Bayesien-Rust.ipynb`, dont la navigation se termine par `| [jumeau Python](…) | [jumeau C#](…)`) ; le reste de la cellule 0 (titre, paragraphes numérotés et ligne « **Noyau** : `python3` ») est repris à l'identique (voir « Prose »).
- **Exécution intégrale** sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent. Aucun `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, ni `unwrap()`/`expect()`. Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Tolerances

La page n'imprime que des rationnels exacts, des entiers et des chaînes : **aucune tolérance numérique**. Chaque ligne imprimée se compare à l'octet près, espaces compris. Une différence sur une fraction ou sur un compteur est un **défaut**, pas une tolérance à déclarer.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 3 | trois lignes — 293 caractères | aucune | la sortie committée de la cellule 3, à l'octet près |
| 4 | trente lignes — 1184 caractères | aucune | la sortie committée de la cellule 4, à l'octet près |
| 7 | cinq lignes — 603 caractères | aucune | la sortie committée de la cellule 7, à l'octet près |
| 10 | onze lignes — 658 caractères | aucune | la sortie committée de la cellule 10, à l'octet près |
| 14 | une ligne — 23 caractères | aucune | la sortie committée de la cellule 14, à l'octet près |
| 16 | aucune sortie | aucune | la cellule 16 de la source (aucune sortie) |
| 18 | deux lignes — 90 caractères | aucune | la sortie committée de la cellule 18, à l'octet près |

Les seize cellules markdown sont reprises **intégralement**, aux trois exceptions documentées dans « Prose » ; elles ne sont pas des cellules de code et ne portent donc aucune tolérance.

## Interdits

- **Aucune constante recopiée d'une sortie Python** : aucune des 22 fractions imprimées n'est un littéral du jumeau.
- **Aucune API Python dans la prose ni dans un commentaire** : ni `Fraction`, ni `defaultdict`, ni `product`, ni `sorted`, ni le nom de la bibliothèque de la source. La prose et les commentaires nomment des objets Rust ; aucun identifiant cité n'est absent du code.
- **Une seule crate** : `num-rational`. Aucun pont Python, aucun réseau, aucune clé, aucune horloge, aucun accès disque, aucun solveur, aucune figure.
- **Assertions.** Aucun littéral figé dans une assertion (la forme qui a fait refusier le lot 43) ; aucune expression comparée à elle-même ; aucune assertion qui ne puisse pas échouer.
- **Interdits dans le code** : `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, et `unwrap()`/`expect()` hors nécessité documentée.
- **Parité.** Le carnet ne parle pas de sa vérification : ni numéro de cellule de la source, ni « comme en Python ». Au plus une phrase de conclusion sur sa fidélité au jumeau.
- **Annexes de vérification.** Le carnet livré ne porte aucun élément de sa propre vérification : ni tableau d'empreintes par cellule, ni section « source / livrable », ni liste de conformité. Le script de comparaison des données est dans la PR, pas dans le carnet.
- **Emphase.** Les lignes imprimées portent leurs accents à l'octet : le tiret cadratin « — » des trois dernières lignes de la cellule 10 (« le prochain signe seul ne distingue pas. », « l'avenir entier distingue encore. », « toujours sur les signes les plus anciens. »). Le reste des sorties de cette page est sans accent, comme la source.
- **Prose.** Reprise intégrale, aux trois exceptions documentées ; aucune autre reformulation.

---

*Spécification écrite à la main le 01/01 par la lane `myia-ai-01:vllm`. Les faits cités sont mesurés sur `origin/main` = `c737cc7f9a5b` (arbre lu le 01/01 08:05Z) ; la source est le blob `0dd0f3e84e2e` (dernier commit `8847f33880`, 01/01). L'amorce et le contrôle ont été exécutés le 01/01 à 08:15Z sur le siège ai-01, noyau `rust` (evcxr), crate `num-rational` 0.4 seule, puis rejoués par la lane indépendamment de l'agent qui les avait produits.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
