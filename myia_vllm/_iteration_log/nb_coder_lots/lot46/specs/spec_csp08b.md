[SPEC-DRAFT] CSP-08b-Spatial-RCC8 : portage Rust (jumeau, `std` seule)

Grain: portage-rust/Search -- lane myia-ai-01:vllm
Cible : `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb`

Parent : 36437

## Objet

Jumeau Rust de la page « Raisonnement spatial qualitatif avec RCC8 » : les huit relations et leur converse, la **table de composition** (64 entrées), la composition de disjonctions, la **fermeture par chemins**, un contre-exemple à quatre régions dont la fermeture ne détecte pas l'incohérence, et les vérifications (non-mutation, point fixe, converses). Mesuré : **aucun** aléa, **aucun** disque, **aucun** réseau, **aucune** horloge, **aucun** solveur (l'énumération des 32 affectations est faite à la main), **aucune** figure. Vingt-deux cellules, dont **neuf** de code ; **trois ébauches d'exercice** (cellules 4, 8, 14), rendues telles quelles.

- Source Python : `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Python.ipynb` (22 cellules ; code : 2, 4, 6, 8, 10, 12, 14, 16, 19 ; blob `7eed89cbe519`, dernier commit `69536d2b12`, 31/12)
- Cible Rust : `MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; **aucune dépendance** : la crate standard seule, **aucun** `:dep`, **aucune** crate.
- Le dossier `Search/Part2-CSP/` porte un `README.md` dont deux lignes nomment la page (mesuré : la ligne 39, ligne de tableau, et la ligne 127, prose).

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `RELATIONS = frozenset({"DC", "EC", "PO", "EQ", "TPP", "NTPP", "TPPi", "NTPPi"})` | données | les huit relations ; la converse **construite en deux temps** comme la source ; ses deux tests de forme ; deux lignes imprimées |
| 4 | `# TODO étudiant : construire la converse de chaque relation de la contrainte.` | ébauche | `fn converse_ensemble(_relations: &Relations) -> Option<Relations> { None }` ; la phrase imprimée |
| 6 | `# Adapté de la table MIT du projet O1 ; notice de licence en fin de carnet.` | données | l'ordre des colonnes et les huit lignes de la table, **les mêmes chaînes que la source** (`*` compris) ; la table de 64 entrées construite dessus ; ses trois tests de forme ; deux lignes imprimées |
| 8 | `# TODO étudiant : composer deux ensembles de relations avec TABLE.` | ébauche | `fn composer_ensembles(_gauche: &Relations, _droite: &Relations) -> Option<Relations> { None }` ; la phrase imprimée |
| 10 | `from itertools import permutations` | calcul | `inverse_ensemble`, `composition`, `fermeture_chemins` — mêmes noms, même arité ; la phrase imprimée |
| 12 | `# Deux inclusions successives restreignent la relation entre les extrémités.` | calcul et impression | la chaîne `A → B → C`, sa fermeture, le réseau contredit ; deux lignes imprimées (`True`, `['NTPP', 'TPP']`, `False`) |
| 14 | `# TODO étudiant : créer un nouveau réseau et appeler fermeture_chemins.` | ébauche | `let reseau_exercice: Option<Reseau> = None;` ; la phrase imprimée |
| 16 | `from itertools import product` | calcul et impression | le témoin à quatre régions, sa fermeture, l'énumération des 32 affectations atomiques ; deux lignes imprimées |
| 19 | `# Réappliquer la fermeture doit conserver le réseau déjà stabilisé et son entrée.` | calcul | non-mutation, point fixe, converses, second réseau contredit ; quatre assertions ; une ligne imprimée |

Les treize cellules markdown sont reprises telles quelles ; la seule réécriture est en **cellule 7** (voir « Prose »).

## Les règles, mesurées

**Les objets.** Une contrainte est un **ensemble** de relations : dans le jumeau, une collection d'ensembles de la crate standard (`HashSet<&'static str>`). La table et un réseau sont des associations dont la clé est la paire ordonnée des deux régions (`HashMap<(&'static str, &'static str), …>`). Précédent fusionné : Dynamics-04c-Cooperation-Payorienne-Kripke.

**Les données de module lues par des fonctions.** En Rust, une fonction ne lit pas une variable de cellule. La liste des huit relations, l'ordre des colonnes et les lignes de la table sont des **constantes** (`RELATIONS`, `ORDRE`, `LIGNES`) ; la converse et la table sont des tables construites une fois, à leur premier usage, par une fonction qui les garde (`fn converse()` et `fn table()` : un `static … : OnceLock<…>` **dans** la fonction, qui rend une référence). La table est **construite** à partir de `ORDRE` et de `LIGNES` comme la source le fait — une entrée par paire ordonnée, `*` devenant les huit relations — et non écrite entrée par entrée.

**Les formes imprimées** sont celles de la source, à l'octet : un verdict `True` ou `False`, une contrainte triée `['NTPP', 'TPP']`.

**Les deux levées d'exception de la source** (`Sommets répétés`, `Contrainte invalide`) sont des gardes d'entrée, jamais déclenchées dans le carnet. Dans le jumeau ce sont des **assertions de garde** : `assert!(condition, "message")`. Pas un `panic!` : le contrat des carnets Rust lit un `panic!` seul dans son bloc comme une ébauche d'exercice.

**L'ordre d'énumération** est celui de la source : les triplets de sommets dans l'ordre où ils sont donnés (jamais triés) ; les 32 affectations atomiques du témoin avec les paires dans l'ordre du témoin, chaque domaine trié, le compteur avançant sur la dernière paire d'abord. Mesuré le 01/01 à 08:14Z, sur les cellules finales : un relevé a été ajouté dans la boucle de chacun des deux côtés (les six choix de l'affectation et le nombre de triangles orientés violés par cette affectation) ; les **32 relevés sont identiques ligne à ligne** entre Python et Rust, et aucune des 32 affectations ne viole moins de 6 triangles (le minimum mesuré est 6, le maximum 24).

**Les données recopiées se vérifient par script.** Mesuré sur l'amorce : **deux erreurs de recopie à l'œil en une passe**, toutes deux arrêtées par une assertion de la page — une entrée de la table sur 64 (`(TPPi, NTPPi)` lue `TPPi` au lieu de `NTPPi` : le test de converse de la cellule 6 échoue) et une ligne du témoin sur six (la paire `("3", "4")` lue `{TPP, NTPPi}` au lieu de `{TPP, TPPi}` : une affectation devient compatible, l'assertion de la cellule 16 échoue). Règle : les 64 entrées et les 12 contraintes des trois réseaux sont **comparées à la source exécutée par un script** avant la livraison ; le résultat du script (nombre de valeurs comparées, écarts) est dans le corps de la PR.

## Amorce du spécifieur — EXÉCUTÉE le 01/01 sur le siège ai-01

Amorce écrite et exécutée **avant** que la page parte au codeur, sous le noyau `rust` (evcxr), dans un noyau neuf, **sans aucune crate**.

**Résultat : les neuf cellules de code comparées sont identiques, caractère par caractère, aux sorties commitées de la source** (comparaison faite sur le flux imprimé de chaque cellule) :

| Cellule source | Rust contre Python | Caractères | Lignes | Durée |
|---|---|---|---|---|
| 2 | IDENTIQUE | 79 / 79 | 2 | 2,8 s |
| 4 | IDENTIQUE | 53 / 53 | 1 | 0,6 s |
| 6 | IDENTIQUE | 97 / 97 | 2 | 0,9 s |
| 8 | IDENTIQUE | 54 / 54 | 1 | 0,6 s |
| 10 | IDENTIQUE | 70 / 70 | 1 | 0,7 s |
| 12 | IDENTIQUE | 70 / 70 | 2 | 1,0 s |
| 14 | IDENTIQUE | 62 / 62 | 1 | 0,6 s |
| 16 | IDENTIQUE | 93 / 93 | 2 | 1,5 s |
| 19 | IDENTIQUE | 71 / 71 | 1 | 1,1 s |

Neuf cellules sur neuf, 649 caractères, 10,1 s au total. **Données recopiées contre la source exécutée, par script : 64 entrées de la table et 12 contraintes comparées, aucun écart.**

Ce que cela **prouve**, et qui n'était pas mesuré :

1. la page se porte avec la crate standard seule : une fermeture par chemins à point fixe et l'énumération de 32 affectations tiennent dans le noyau, en 1,5 s pour la cellule la plus longue ;
2. les tests de forme de la source (entrées non vides et incluses dans les huit relations, identité par `EQ`, converse d'une composition, involution de la converse) **attrapent une erreur de transcription de la table** : ils sont utiles et doivent rester ;
3. l'énumération des affectations atomiques suit la source affectation par affectation : les 32 relevés (choix et nombre de triangles violés) sont identiques des deux côtés, mesurés le 01/01 à 08:14Z (voir « L'ordre d'énumération »).

## Le contrôle du coordinateur — EXÉCUTÉ le 01/01

**Changer une entrée du carnet Python ET du portage, et vérifier que les deux sorties bougent de la même façon.**

L'entrée désignée par cette spec est **le domaine de la paire `("3", "4")` du témoin : `{TPP, TPPi}` devient `{TPP, NTPPi}`** (en Python : la ligne `("3", "4"): {"TPP", "TPPi"},` de la cellule 16 ; en Rust : la contrainte correspondante du témoin).

**Propriété de la page, établie par l'examen de son code** (et non par une mesure exhaustive) : **chacune de ses valeurs imprimées est épinglée par une assertion de sa propre cellule** — le nombre de compositions et l'image d'une composition (cellule 6), les deux verdicts de la chaîne (cellule 12), le nombre d'affectations examinées et le nombre de compatibles (cellule 16) ; les autres lignes imprimées sont des chaînes littérales de la source. Les entrées de la table sont fixées deux à deux par le test de converse (une entrée et son image par la converse changent ensemble, et le test échoue alors) ; les tailles des domaines fixent le compte 32. **Aucun changement d'une seule entrée ne déplace donc une ligne imprimée sans faire échouer une garde des deux côtés** : le contrôle se lit sur ce que les deux côtés calculent et sur la garde qui tombe.

**Contrôle exécuté le 01/01 sur le siège ai-01**, la source Python rejouée dans un noyau neuf, le portage dans un noyau `rust` neuf :

- à l'entrée changée, le témoin reste stable par fermeture (`True` des deux côtés) et **une affectation atomique devient compatible** : le compte des compatibles passe de `0` à `1`, les examinées restant à `32` — **mesuré des deux côtés** (Python : la cellule 16 exécutée sans sa dernière assertion ; Rust : de même) ;
- aussi **la dernière assertion de la cellule 16** (`examines == 32 and compatibles == 0`) **échoue des deux côtés**, avant la première ligne imprimée : côté Python c'est l'assertion de la ligne 26 de la cellule, côté Rust le message est `assertion failed: examines == 32 && compatibles == 0` ;
- les **huit autres cellules ne bougent pas** et restent **identiques à l'octet** (79, 53, 97, 54, 70, 70, 62 et 71 caractères) ;
- le contrôle à reproduire à la livraison est celui-là.

**Un second contrôle a été exécuté le 01/01 à 08:16Z, sur la table** : une entrée de la table est rendue fausse des deux côtés (la ligne « TPPi », colonne « NTPPi », passe de `NTPPi` à `TPPi`). Résultat : **l'assertion de converse de la cellule 6 échoue des deux côtés**, avant la première ligne imprimée — côté Python une `AssertionError`, côté Rust `assertion failed: RELATIONS.iter().all(|a| …)` ; les **huit autres cellules ne bougent pas** et restent identiques à l'octet. C'est le même mécanisme que le contrôle du témoin, sur une autre garde.

## Acceptation

- **Structure.** Mêmes cellules que la source, mêmes indices, mêmes types (le portage n'ajoute ni ne retire de cellule). Les fonctions gardent le nom et l'arité de la source — `converse_ensemble`, `composer_ensembles` (ébauches), `inverse_ensemble`, `composition`, `fermeture_chemins` — et chacune reste dans la cellule dont le texte l'explique. `fermeture_chemins` rend le couple (cohérent par chemins, réseau réduit) et **ne modifie pas son entrée** : la cellule 19 le vérifie.
- **Les ébauches.** Trois cellules d'exercice restent des ébauches exécutables : une fonction qui rend `None` dans la source rend `None` d'un `Option` dans le jumeau (ses paramètres gardent leur nom, précédé de `_` s'ils ne sont pas lus) ; la variable de la cellule 14 est un `Option` sans valeur. Leurs phrases imprimées sont celles de la source. Le carnet s'exécute de bout en bout, exercices non complétés.
- **Les données.** Les seules données du carnet sont celles de la source : les huit relations, les huit lignes de la table et l'ordre de ses colonnes, les deux réseaux de la cellule 12, les six domaines du témoin, le second réseau de la cellule 19. Elles sont **comparées à la source exécutée par un script** avant la livraison (64 entrées, 12 contraintes).
- **Aucune constante recopiée d'une sortie Python.** `64`, `['NTPP', 'TPP']`, les deux `True`, le `False`, `32`, `0` et les deux verdicts de la cellule 16 sont des **SORTIES** : la taille de la table, une composition triée, un booléen calculé, un compte d'affectations examinées et un compte de compatibles — jamais des littéraux, jamais des valeurs d'un contrôle, jamais des valeurs par défaut.
- **Seconde voie.** Les tests de forme de la source sont la seconde voie des données recopiées : entrées de la table non vides et incluses dans les huit relations, identité par `EQ`, converse d'une composition, involution de la converse, stabilité du témoin, non-mutation, point fixe, converses d'un réseau réduit. Ils restent **capables d'échouer** (mesuré : l'un d'eux a arrêté une erreur de transcription). Aucune assertion ne compare une expression à elle-même ; aucune ne reproduit un nombre imprimé.
- **Prose.** Les treize cellules markdown sont reprises **intégralement**, à une exception : en **cellule 7**, « en réunissant les résultats de `TABLE[a, b]` pour toutes leurs paires » nomme un identifiant sous une syntaxe d'indexation propre à Python ; la phrase devient « en réunissant les résultats de `TABLE` pour toutes leurs paires » (le jumeau garde une table de ce nom). Le texte de licence de la cellule 21 est reproduit à l'octet. Aucune autre reformulation.
- **Registre des jumeaux Rust (règle du coordinateur du 30/12).** La PR de livraison crée la **fiche de paire** qui déclare ce carnet par la clé `rust:` — `python scripts/notebook_tools/rust_twin_registry.py write --rust MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb --note "<phrase mesurée>"` (mesuré : **aucune** fiche de paire n'existe pour cette page) — puis l'**attestation de parité** première main (`scripts/notebook_tools/check_twin_parity.py --update --pair "<nom>" --by <lane>`), **après** le commit du carnet (l'outil compare au blob de HEAD), puis l'entrée `rust_conformance.d/csp-08b-spatial-rcc8.yaml` avec **une mesure par cellule comparée** (neuf). Sans fiche, la garde est rouge.
- **Lien entrant.** La ligne de navigation de la cellule markdown 0 de la **source** — `**Navigation** : [CSP-08 — Raisonnement temporel](CSP-08-Temporal-Python.ipynb) | [Index CSP](README.md)` — reçoit le lien du jumeau à la fin de la ligne : ` | [jumeau Rust](CSP-08b-Spatial-RCC8-Rust.ipynb)` (forme mesurée sur la source du CSP-08, même dossier : `… | [jumeau Rust](CSP-08-Temporal-Rust.ipynb)`). La cellule markdown 0 du **jumeau** reprend celle de la source, navigation comprise, en remplaçant le lien du jumeau Rust par celui du jumeau Python — cette page n'a pas de jumeau C# : `**Navigation** : [CSP-08 — Raisonnement temporel](CSP-08-Temporal-Python.ipynb) | [Index CSP](README.md) | [jumeau Python](CSP-08b-Spatial-RCC8-Python.ipynb)` (forme mesurée sur `CSP-08-Temporal-Rust.ipynb`, dont la navigation se termine par `| [jumeau Python](…) | [jumeau C#](…)`) ; il ajoute après la navigation une ligne d'environnement, comme `CSP-08-Temporal-Rust.ipynb` : `**Rust `std` seul** : ce carnet n'utilise aucune crate.` Les autres lignes de la cellule 0 (Prérequis, durée, paragraphes) sont reprises à l'identique. Dans le `README.md` du dossier, la ligne 39 (`| 8b | Raisonnement spatial qualitatif — [Python](CSP-08b-Spatial-RCC8-Python.ipynb) |`) reçoit ` · [Rust](CSP-08b-Spatial-RCC8-Rust.ipynb)` à la suite du lien Python (forme mesurée sur les lignes 38 et 40 du même tableau : `[Python](…) · [C#](…) · [Rust](…)`) ; la ligne 127 de prose reste telle quelle (elle nomme la page, pas ses jumeaux).
- **Exécution intégrale** sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent. Aucun `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, ni `unwrap()`/`expect()`. Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Tolerances

La page n'imprime que des chaînes, des noms de relations et des entiers : **aucune tolérance numérique**. Chaque ligne imprimée se compare à l'octet près. Une différence sur un nom, un espace ou un compte est un **défaut**, pas une tolérance à déclarer.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2 | deux lignes — 79 caractères | aucune | la sortie committée de la cellule 2, à l'octet près |
| 4 | une ligne — 53 caractères | aucune | la sortie committée de la cellule 4, à l'octet près |
| 6 | deux lignes — 97 caractères | aucune | la sortie committée de la cellule 6, à l'octet près |
| 8 | une ligne — 54 caractères | aucune | la sortie committée de la cellule 8, à l'octet près |
| 10 | une ligne — 70 caractères | aucune | la sortie committée de la cellule 10, à l'octet près |
| 12 | deux lignes — 70 caractères | aucune | la sortie committée de la cellule 12, à l'octet près |
| 14 | une ligne — 62 caractères | aucune | la sortie committée de la cellule 14, à l'octet près |
| 16 | deux lignes — 93 caractères | aucune | la sortie committée de la cellule 16, à l'octet près |
| 19 | une ligne — 71 caractères | aucune | la sortie committée de la cellule 19, à l'octet près |

Les treize cellules markdown sont reprises **intégralement**, à l'exception documentée dans « Prose » ; elles ne sont pas des cellules de code et ne portent donc aucune tolérance.

## Interdits

- **Aucune constante recopiée d'une sortie Python** : aucun compte, aucun verdict, aucune contrainte triée n'est un littéral du jumeau.
- **Aucune API Python dans la prose ni dans un commentaire** : ni le nom des types d'ensemble ou de dictionnaire de Python, ni celui du module d'itération, ni `frozenset`, ni `permutations`, ni `product`, ni la forme d'indexation `TABLE[a, b]`. La prose et les commentaires nomment des objets Rust ; aucun identifiant cité n'est absent du code.
- **Aucune dépendance** : la crate standard seule, aucun `:dep`, aucune crate, aucun pont Python, aucun réseau, aucune clé, aucune horloge, aucun accès disque, aucun solveur, aucune figure.
- **Assertions.** Aucun nombre lu dans les sorties du jumeau Python ne figure dans un `assert!`. Une assertion vérifie soit une propriété vraie quel que soit le paramètre, soit une valeur **retrouvée par une seconde voie** ; une expression comparée à elle-même n'est pas un contrôle.
- **Interdits dans le code** : `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, et `unwrap()`/`expect()` hors nécessité documentée.
- **Parité.** Le carnet ne parle pas de sa vérification : ni numéro de cellule de la source, ni « comme en Python ». Au plus une phrase de conclusion sur sa fidélité au jumeau.
- **Annexes de vérification.** Le carnet livré ne porte aucun élément de sa propre vérification : ni tableau d'empreintes par cellule, ni section « source / livrable », ni liste de conformité. Le script de comparaison des données est dans la PR, pas dans le carnet.
- **Emphase.** Les lignes imprimées portent leurs accents à l'octet (mesuré, cellule par cellule) : « à compléter » (cellules 4 et 8), « identité », « vérifiées », « composé » (cellule 6), « définie » (cellule 10), « Chaîne » (cellule 12), « inchangés », « examinées » (cellule 16), « vérifiés » (cellule 19). Ni tiret cadratin ni espace insécable dans les sorties de cette page (mesuré).
- **Prose.** Reprise intégrale, à l'exception documentée ; aucune reformulation.

---

*Spécification écrite à la main le 01/01 par la lane `myia-ai-01:vllm`. Les faits cités sont mesurés sur `origin/main` = `c737cc7f9a5b` (arbre lu le 01/01 08:05Z) ; la source est le blob `7eed89cbe519` (dernier commit `69536d2b12`, 31/12). L'amorce (07:59Z), la comparaison des données et le contrôle (08:00Z) ont été exécutés le 01/01 sur le siège ai-01, noyau `rust` (evcxr), sans aucune crate.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
