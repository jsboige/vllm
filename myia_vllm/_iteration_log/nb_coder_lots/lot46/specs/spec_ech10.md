[SPEC-DRAFT] Echelles-10-Flot-Renormalisation : portage Rust (jumeau, crate standard seule)

Grain: portage-rust/Physique -- lane myia-ai-01:vllm
Cible : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Rust.ipynb`

Parent : 36437

## Objet

Jumeau Rust de la page « Flot de renormalisation et changement d'échelle » : un **modèle jouet** de couplage sans dimension, sa **fonction bêta** `b g³ − c g`, ses **points fixes** et leur attractivité, l'**intégration du flot** par Runge-Kutta d'ordre 4, sa **forme fermée** obtenue par séparation des variables, la **limite dans l'IR** et l'**instant du pole**, puis deux **contre-témoins** (l'instrument de comparaison refuse-t-il une valeur fausse ? détecte-t-il un modèle faux ?). Mesuré : **aucun** aléa, **aucun** disque, **aucun** réseau, **aucune** horloge, **aucun** solveur, **aucune** figure. Vingt-quatre cellules, dont **neuf** de code ; **trois cellules d'exercice** (16, 18, 20).

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Python.ipynb` (24 cellules ; code : 2, 4, 6, 8, 10, 12, 16, 18, 20 ; blob `ea27dfa02d7b`, dernier commit `04768608bf`, 31/12)
- Jumeau C# déjà livré : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-CSharp.ipynb` (blob `becc76e760f9`)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; **aucune dépendance** : la crate standard seule, **aucun** `:dep`, **aucune** crate. La source n'utilise que `math` ; en Rust, `sqrt`, `exp`, `ln` et `copysign` sont dans la crate standard, au même bit près (mesuré : 1 060 valeurs du flot comparées **au bit**, 0 écart ; la forme fermée, 8 instants, 0 écart).
- Le dossier `SciencesCalcul/Physique/Echelles/` porte un `README.md` dont la ligne 60 (prose) nomme la page.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `import math` | données et impression | les quatre constantes du modèle (`B`, `C`, `G0`, `MU0`) et les deux lignes imprimées |
| 4 | `def beta(g, b=B, c=C):` | calcul et impression | `beta(g)`, `beta_prime(g)`, `points_fixes()` — arité minimale ; les points fixes, leur nature, et la dernière ligne |
| 6 | `CAP = 1.0e3   # écrêtage de sécurité : évite le débordement numérique après le pole` | calcul et impression | `CAP`, `borne(g)`, `rk4(g0, t0, t1, n, f)`, `g_au(t, g0, n, f)` ; les huit temps du flot et la limite IR |
| 8 | `def forme_fermee(g0, t, b=B, c=C):` | calcul et impression | la forme fermée, l'en-tête du tableau, les huit lignes (intégration, forme fermée, écart relatif) |
| 10 | `# Contrôle 2 — la limite dans l'IR doit être le point fixe non trivial.` | calcul et impression | le point fixe non trivial, la limite IR **calculée une seule fois** et partagée, l'instant du pole (forme fermée et pole exact) |
| 12 | `def beta_inversee(g, b=B, c=C):` | calcul et impression | le modèle inversé (`−beta`), l'instrument de comparaison (mesure correcte, mesure fausse, modèle inversé) et ses trois verdicts |
| 16 | `# TODO étudiant : dichotomer sur beta(g), puis vérifier beta(g*) = 0 et comparer à sqrt(c/b).` | ébauche d'exercice | le commentaire et la phrase imprimée ; **aucune** fonction inventée |
| 18 | `# TODO étudiant : mesurer le franchissement, en déduire l'instant du pole, puis étudier sa dépendance en g0.` | ébauche d'exercice | idem |
| 20 | `# TODO étudiant : ajuster ln\|g - g*\| en fonction de t sur deux plages, puis comparer à beta'(g*).` | ébauche d'exercice | idem |

Les quinze cellules markdown sont reprises telles quelles.

## Les règles, mesurées

**L'écriture d'un flottant.** `print(f"Modèle chargé : b = {B}, c = {C}, …")` écrit le flottant par la représentation **courte qui se relit** : `1.0`, `0.04`, `0.1`. Rust écrit `1` pour `1.0` ; le jumeau porte donc une fonction d'écriture (`py_repr`) qui reproduit cette forme — **vérifiée par sonde sur 32 valeurs contre la représentation de la source, 0 écart** : « .0 » ajouté pour un entier, notation exponentielle hors de la plage où la décimale suffit.

**L'exposant.** La source écrit `f"{ecart:16.3e}"` et `f"{beta(g):+.2e}"` ; Rust écrit `1.805e-6` là où la source écrit `1.805e-06` (ni signe `+`, ni zéro initial). Le jumeau réécrit donc l'exposant par une fonction dédiée : signe explicite, au moins deux chiffres. Les deux formes sont **mesurées** sur les sorties de la page.

**L'alignement.** Rust aligne les **chaînes à gauche** par défaut, la source à droite : `{:16}` sur une chaîne met le remplissage **après**, il faut `{:>16}`. Même remarque pour l'en-tête `f"{'t':>8} {'g (RK4)':>14}"` : les chaînes s'alignent à gauche en Rust, il faut `>` explicite. Les alignements numériques (`{:8.1}`, `{:14.9}`, `{:+7.1}`, `{:+.4}`, `{:4}`) se comportent comme la source.

**L'ordre des opérations flottantes est celui de la source**, à l'identique : `k1 + 2 * k2 + 2 * k3 + k4` évalué de gauche à droite, `(h / 6.0) * (…)`, `0.5 * h * k1` évalué comme `(0.5 * h) * k1`. Ni somme compensée, ni réécriture algébrique, ni changement d'ordre des additions. C'est mesuré : 1 060 valeurs du flot comparées **au bit** entre les deux côtés, 0 écart.

**Les puissances.** `g**3` et `g**2` de la source deviennent `g.powf(3.0)` et `g.powf(2.0)` : même résultat au bit près (mesuré). `math.copysign(math.sqrt(c / D), g0)` devient la racine carrée signée par le signe de `g0`.

**Les constantes et les données de module.** `B`, `C`, `G0`, `MU0` (cellule 2), `CAP` (cellule 6), `G1`, `SEUIL`, `T_MAX` (cellule 10) sont des **constantes** : une fonction Rust ne lit pas une variable de cellule. `limite_ir`, variable de cellule dans la source et réutilisée par la cellule 12, devient une fonction qui la calcule **une seule fois** et la garde (un `static` initialisé à la demande), comme la source la calcule une seule fois.

**Un écart d'API, documenté.** La source donne des valeurs par défaut à ses fonctions (`b=B`, `c=C`, `n=20000`, `f=beta`) ; Rust n'a pas d'argument par défaut. Le jumeau garde l'**arité minimale** quand les paramètres sont redondants avec les constantes (`beta(g)`, `beta_prime(g)`, `points_fixes()`) et passe explicitement ce qui est nécessaire : `g_au(t, g0, n, f)` garde ses quatre paramètres utiles (le pas `n` et le flot `f` sont utilisés par les cellules 6, 10 et 12, que la source passe par mots-clés). Les noms et l'ordre des paramètres sont ceux de la source.

**Les contrôles de la page ne sont pas des assertions.** La source **n'a aucune assertion** : ses contrôles sont des impressions de verdicts (« accepté », « REFUSÉ », « Détection de la dérive : oui »). Le jumeau reproduit ces verdicts par une fonction de comparaison (`comparer`) qui renvoie l'écart et la phrase ; **il n'invente pas d'assertion** et n'en retire pas.

**Les cellules d'exercice ne reçoivent aucun squelette.** Les cellules 16, 18 et 20 de la source ne contiennent qu'un commentaire et une phrase imprimée ; le jumeau les reprend telles quelles (commentaire et phrase). **Aucune** fonction, **aucune** variable n'y est inventée : une ébauche de la source reste une ébauche de la source.

## Amorce du spécifieur — EXÉCUTÉE le 01/01 sur le siège ai-01

Amorce écrite et exécutée **avant** que la page parte au codeur, sous le noyau `rust` (evcxr), dans un noyau neuf, **sans aucune crate**.

**Résultat : les neuf cellules de code comparées sont identiques, caractère par caractère, aux sorties commitées de la source** (comparaison faite sur le flux imprimé de chaque cellule) :

| Cellule source | Rust contre Python | Caractères | Lignes | Durée |
|---|---|---|---|---|
| 2 | IDENTIQUE | 133 / 133 | 2 | 0,6 s |
| 4 | IDENTIQUE | 347 / 347 | 5 | 0,5 s |
| 6 | IDENTIQUE | 309 / 309 | 9 | 2,9 s |
| 8 | IDENTIQUE | 561 / 561 | 10 | 0,7 s |
| 10 | IDENTIQUE | 384 / 384 | 11 | 0,9 s |
| 12 | IDENTIQUE | 451 / 451 | 9 | 0,7 s |
| 16 | IDENTIQUE | 23 / 23 | 1 | 0,6 s |
| 18 | IDENTIQUE | 23 / 23 | 1 | 0,6 s |
| 20 | IDENTIQUE | 23 / 23 | 1 | 0,8 s |

Neuf cellules sur neuf, 2 254 caractères, 8,7 s au total. **Données recopiées comparées à la source exécutée, par script : 86 valeurs, aucun écart** (9 constantes nommées, 18 valeurs de tableaux, 59 fragments de texte, 62 littéraux numériques présents côté Rust).

Ce que cela **prouve**, et qui n'était pas mesuré :

1. la page se porte avec la **crate standard seule** : l'intégration, la forme fermée et les contre-témoins tiennent dans le noyau, en 2,9 s pour la cellule la plus longue ;
2. l'écriture des flottants et des exposants se reproduit **au bit près** quand l'ordre des opérations est celui de la source (mesuré : 1 060 valeurs du flot, 8 instants de la forme fermée, 0 écart) ;
3. l'alignement à droite des chaînes, qui est l'écart le plus silencieux entre Rust et Python, est maîtrisé ;
4. les trois cellules d'exercice s'impriment comme dans la source, sans squelette inventé.

## Le contrôle du coordinateur — EXÉCUTÉ le 01/01

**Changer une entrée du carnet Python ET du portage, et vérifier que les deux sorties bougent de la même façon.**

L'entrée désignée par cette spec est **le coefficient linéaire `C` : `0.04` devient `0.05`** (en Python : `C = 0.04` devient `C = 0.05` ; en Rust : `const C: f64 = 0.04;` devient `const C: f64 = 0.05;`). C'est l'entrée qui change tout le flot : le changement se propage aux cellules 4, 6, 8, 10 et 12, qui lisent la même constante.

**Contrôle exécuté le 01/01 sur le siège ai-01**, la source Python rejouée dans un noyau neuf, le portage dans un noyau `rust` neuf :

- **six cellules bougent des deux côtés** (2, 4, 6, 8, 10, 12) et leurs sorties changées sont **identiques à l'octet** des deux côtés (133, 347, 309, 561, 384 et 451 caractères) ;
- les **trois cellules d'exercice ne bougent pas** et restent identiques (23 caractères chacune) ;
- les contrôles de la page **restent vrais des deux côtés** : l'instrument accepte la mesure correcte, refuse la mesure fausse de +1 %, et détecte la dérive du modèle inversé ; la limite IR reste à `1,4 × 10⁻⁷` du point fixe non trivial ;
- accord du mouvement et des sorties : **9 / 9 cellules portées**.

## Acceptation

- **Structure.** Mêmes cellules que la source, mêmes indices, mêmes types (le portage n'ajoute ni ne retire de cellule). Les fonctions gardent le nom de la source et l'ordre de ses paramètres : `beta`, `beta_prime`, `points_fixes`, `borne`, `rk4`, `g_au`, `forme_fermee`, `beta_inversee`, `comparer` — et chacune reste dans la cellule dont le texte l'explique.
- **Aucune dépendance** : la crate standard seule, aucun `:dep`, aucune crate, aucun pont Python, aucun réseau, aucune clé, aucune horloge, aucun accès disque, aucun solveur, aucune figure.
- **Aucune constante recopiée d'une sortie Python.** `B`, `C`, `G0`, `MU0`, `CAP`, `G1`, `SEUIL`, `T_MAX` sont les **données de la source** ; tout le reste (`beta(g)`, les points fixes, le flot, la forme fermée, la limite IR, l'instant du pole, les écarts) est **calculé**. Les nombres des sorties (les `0.199899437`, les `1.805e-15`, les `0.2236066609`) ne figurent dans aucun calcul du jumeau.
- **Aucune assertion n'est ajoutée** : la source n'en a pas, et les contrôles de la page sont des verdicts imprimés. Aucun littéral figé, aucune expression comparée à elle-même.
- **Prose.** Les quinze cellules markdown sont reprises **intégralement**, sans exception : aucune API Python n'y est citée (les notations `\sqrt`, `\ln`, `\lambda` sont des notations mathématiques, pas des identifiants ; mesuré). Aucune autre reformulation.
- **Registre des jumeaux Rust (règle du coordinateur du 30/12).** Cette page a **déjà une fiche de paire** pour son jumeau C# (mesuré : `scripts/notebook_tools/twin_pairs.d/echelles-10-flot-renormalisation-c.yaml`, avec une attestation du 31/12) : la PR de livraison **y ajoute le côté Rust** (`python scripts/notebook_tools/rust_twin_registry.py write --rust MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Rust.ipynb --note "<phrase mesurée>"`), puis l'**attestation de parité** première main (`scripts/notebook_tools/check_twin_parity.py --update --pair "<nom>" --by <lane>`), **après** le commit du carnet (l'outil compare au blob de HEAD), puis l'entrée `rust_conformance.d/echelles-10-flot-renormalisation.yaml` avec **une mesure par cellule comparée** (neuf). Sans l'inscription, la garde est rouge.
- **Lien entrant.** La ligne de navigation de la cellule markdown 0 de la **source** — `[↑ Échelles](README.md) · [Précédent : horizons cosmologiques](Echelles-09-Horizons-Cosmologiques-Python.ipynb) · [Physique](../README.md) | [jumeau C#](Echelles-10-Flot-Renormalisation-CSharp.ipynb)` — reçoit le lien du jumeau à la fin : ` | [jumeau Rust](Echelles-10-Flot-Renormalisation-Rust.ipynb)` (forme mesurée sur la source de l'Échelles-09, même dossier). La cellule markdown 0 du **jumeau** reprend celle de la source, navigation comprise, en remplaçant **le seul lien ajouté** (celui du jumeau Rust) par celui du jumeau Python, le lien C# restant en place : `… | [jumeau C#](Echelles-10-Flot-Renormalisation-CSharp.ipynb) | [jumeau Python](Echelles-10-Flot-Renormalisation-Python.ipynb)` (forme mesurée sur `Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb`, dont la navigation se termine par `| [jumeau Python](…)`, et sur `CSP-08-Temporal-Rust.ipynb`) ; il ajoute après la ligne « Durée estimée » une ligne d'environnement, comme le jumeau de l'Échelles-08 : `**Environnement** : Rust (evcxr) ; bibliothèque standard seule.` Dans le `README.md` du dossier, la ligne 60 (`[Échelles-10 — Flot de renormalisation et changement d'échelle](Echelles-10-Flot-Renormalisation-Python.ipynb) · [jumeau C#](Echelles-10-Flot-Renormalisation-CSharp.ipynb) ferme le parcours.`) reçoit ` · [jumeau Rust](Echelles-10-Flot-Renormalisation-Rust.ipynb)` **entre le lien de la page et le lien C#** (forme mesurée sur les lignes 34, 38, 42, 46, 50, 56 et 58 du même README : `[page](…-Python.ipynb) · [jumeau Rust](…-Rust.ipynb) · [jumeau C#](…-CSharp.ipynb)`) ; la ligne 82 (paragraphe « Noyau : `python3`… », qui ne mentionne aujourd'hui que le jumeau Rust du carnet 08) reçoit une phrase pour le carnet 10 : « Le jumeau Rust du carnet 10 s'exécute sous le noyau `rust` (evcxr) : les calculs n'emploient que la bibliothèque standard Rust. »
- **Exécution intégrale** sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent. Aucun `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, ni `expect()`. Les `unwrap()` éventuels sont **autorisés uniquement dans l'écriture d'un flottant**, où le découpage est sûr par construction (l'écriture contient toujours un `e`, l'exposant est toujours un entier) — et chacun porte **son commentaire qui le dit**.
- **Le grain est clos sur une PR vérifiée**, pas sur une tentative.

## Tolerances

La page n'imprime que des flottants en format fixe ou exponentiel et des chaînes : **aucune tolérance numérique**. Chaque ligne imprimée se compare à l'octet près, espaces et alignement compris. Une différence sur un chiffre est un **défaut de calcul**, pas une tolérance à déclarer.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2 | deux lignes — 133 caractères | aucune | la sortie committée de la cellule 2, à l'octet près |
| 4 | cinq lignes — 347 caractères | aucune | la sortie committée de la cellule 4, à l'octet près |
| 6 | neuf lignes — 309 caractères | aucune | la sortie committée de la cellule 6, à l'octet près |
| 8 | dix lignes — 561 caractères | aucune | la sortie committée de la cellule 8, à l'octet près |
| 10 | onze lignes — 384 caractères | aucune | la sortie committée de la cellule 10, à l'octet près |
| 12 | neuf lignes — 451 caractères | aucune | la sortie committée de la cellule 12, à l'octet près |
| 16 | une ligne — 23 caractères | aucune | la sortie committée de la cellule 16, à l'octet près |
| 18 | une ligne — 23 caractères | aucune | la sortie committée de la cellule 18, à l'octet près |
| 20 | une ligne — 23 caractères | aucune | la sortie committée de la cellule 20, à l'octet près |

Les quinze cellules markdown sont reprises **intégralement** ; elles ne sont pas des cellules de code et ne portent donc aucune tolérance.

## Interdits

- **Aucune constante recopiée d'une sortie Python** : aucun des nombres imprimés ne figure dans un calcul du jumeau.
- **Aucune API Python dans la prose ni dans un commentaire** : ni `math`, ni `float("nan")`, ni `copysign`, ni le nom d'aucune fonction de la bibliothèque standard de la source. La prose et les commentaires nomment des objets Rust ; aucun identifiant cité n'est absent du code.
- **Aucune dépendance** : crate standard seule.
- **Assertions.** La source n'en a pas : le jumeau n'en ajoute pas. Aucun littéral figé, aucune expression comparée à elle-même.
- **Interdits dans le code** : `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, et `expect()` ; `unwrap()` seulement dans l'écriture d'un flottant, avec son commentaire.
- **Parité.** Le carnet ne parle pas de sa vérification : ni numéro de cellule de la source, ni « comme en Python ». Au plus une phrase de conclusion sur sa fidélité au jumeau.
- **Annexes de vérification.** Le carnet livré ne porte aucun élément de sa propre vérification : ni tableau d'empreintes par cellule, ni section « source / livrable », ni liste de conformité. Le script de comparaison des données est dans la PR, pas dans le carnet.
- **Emphase.** Les lignes imprimées portent leurs accents à l'octet (« Modèle chargé », « répulsif », « Contrôle », « écart », « Contre-témoin », « accepté », « REFUSÉ », « Détection de la dérive », « à compléter ») ; le tiret cadratin « — » des titres de contrôle.
- **Prose.** Reprise intégrale ; aucune reformulation.

---

*Spécification écrite à la main le 01/01 par la lane `myia-ai-01:vllm`. Les faits cités sont mesurés sur `origin/main` = `c737cc7f9a5b` (arbre lu le 01/01 08:05Z) ; la source est le blob `ea27dfa02d7b` (dernier commit `04768608bf`, 31/12). L'amorce et le contrôle ont été exécutés le 01/01 à 08:16Z sur le siège ai-01, noyau `rust` (evcxr), crate standard seule, puis rejoués par la lane indépendamment de l'agent qui les avait produits.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
