[SPEC-DRAFT] Resharp-01-Introduction : portage Rust (jumeau, une crate : `fancy-regex`)

Grain: portage-rust/SymbolicAI -- lane myia-ai-01:vllm
Cible : `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb`

Parent : 36437

## Objet

Jumeau Rust de la page d'accueil Python de l'arc RE-sharp (Varatalu, Veanes et Ernits, arXiv:2407.20479v1) : reconnaître une ligne de Sudoku par un motif d'expressions régulières étendues — `[1-9]{9}` (longueur et alphabet), la conjonction de présence `(?=.*1)…(?=.*9)` qui traduit l'intersection `&` de RE-sharp, puis l'ordre imposé par `(?=.*5.*7)` sur six lignes candidates.

- Source Python : `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Python.ipynb` (11 cellules ; code : 1, 3, 5, 8, 9 ; blob `2844f57212e6`, dernier commit `e6ba2104da`, 31/12)
- Cible Rust : `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb` (à créer ; aucune fiche de paire n'existe pour cette page, mesuré : `grep -i resharp` vide dans `twin_pairs.d/`, `rust_twin_registry*` et `rust_conformance.d/`)
- Noyau canonique : `rust` (evcxr) ; **une seule dépendance** : `:dep fancy-regex = "=0.21.0"`, écrite **une seule fois, en tête de la cellule 1** (première cellule de code). C'est la crate qui porte les assertions d'anticipation (`(?=…)`) : la crate `regex` les refuse (mesuré sur `Sudoku-13-SymbolicAutomata-Rust.ipynb`, cellule 6 : « look-around … is not supported »), et la page est toute entière une leçon sur elles. Aucune autre crate, aucun pont Python.
- Le dossier `SymbolicAI/SMT/Resharp/` porte un `README.md` dont la ligne 17 (tableau, colonne Support) nomme la page.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 1 | `import re` | données et impression | la directive `:dep`, `use fancy_regex::Regex;`, l'aide `bool_py` (« True »/« False ») et l'aide `correspond_entierement` (couverture entière), les six `lignes`, `motif_base`, puis les sept lignes imprimées |
| 3 | `# Traduction de l'intersection RE# : longueur + presence de chaque chiffre.` | calcul et impression | `lookaheads`, `motif_presence`, la ligne « Motif de presence : … » et les sept lignes du tableau (254 caractères) |
| 5 | `# Presence ordonnee : 5 doit précéder 7, en plus de la presence des neuf chiffres.` | calcul et impression | `motif_5_avant_7`, l'en-tête et les six lignes à trois colonnes (226 caractères) |
| 8 | `# Exercice 1 — Presence pour un autre alphabet.` | ébauche d'exercice | la fonction `motif_presence_symboles(symboles: &str) -> Option<String>` qui renvoie `None`, et « Exercice 1 a completer » |
| 9 | `# Exercice 2 — Ordre generique : a avant b.` | ébauche d'exercice | la fonction `accepte_ordre(ligne: &str, a: &str, b: &str) -> Option<bool>` qui renvoie `None`, et « Exercice 2 a completer » |

Les six cellules markdown (indices 0, 2, 4, 6, 7, 10) sont reprises mot pour mot, aux exceptions listées dans « Prose ».

## Les règles, mesurées

**La correspondance entière (`fullmatch`).** La source appelle `motif.fullmatch(ligne)` : le motif doit couvrir toute la chaîne. `fancy_regex::Regex::find` cherche, lui, **n'importe où** : `is_match` seul accepterait `x123456789`. Le jumeau porte donc une aide — `matches!(motif.find(texte), Ok(Some(m)) if m.start() == 0 && m.end() == texte.len())` — et c'est elle qui joue le rôle de `fullmatch`. Le motif affiché (`motif_presence.as_str()`) reste **celui de la source**, sans ancres ajoutées : `(?=.*1)(?=.*2)…(?=.*9)[1-9]{9}`.

**Les booléens.** La source imprime `True`/`False`. Rust imprime `true`/`false`. Le jumeau porte l'aide `bool_py(b: bool) -> &'static str` (« True » / « False ») : mesuré, c'est la forme qui donne la sortie identique à l'octet.

**Un booléen formaté avec une spécification passe par `int`.** En cellule 5, la source écrit `{bool(...):<8}` : Python formate alors `True` comme l'entier `1` — la colonne « presence » imprime `1` ou `0` aligné à gauche sur 8 et **non** `True`/`False` (mesuré : `format(True, "<8") == "1       "`). La dernière colonne, sans spécification, imprime `True`/`False`. Le jumeau reproduit les deux : `"1"`/`"0"` avec `{:<8}`, puis `bool_py(...)` avec `{}`.

**L'alignement à gauche.** `{:<12}` sur une chaîne en Python et en Rust donne le même remplissage à droite ; l'en-tête `{:<12}` + `" | "` + libellé donne les mêmes 12 colonnes. Les accolades littérales du motif (`{9}`) s'écrivent `{{9}}` dans `format!`.

**Le motif affiché.** `motif.pattern` devient `motif.as_str()` ; le motif est construit par la même boucle (`for d in "123456789".chars() { lookaheads.push_str(&format!("(?=.*{})", d)); }`) et compilé par `Regex::new(...).ok()`, qui rend un `Option<Regex>` — jamais `unwrap()`, `expect()`, `panic!` ni `assert!`. Le corps qui se sert du motif se place sous `if let Some(motif) = motif { … };` (voir « Le bras d'erreur de `Regex::new` ») : un motif qui ne compilerait pas ne produit rien, et pour les motifs valides de la page les sorties sont inchangées.

**La fin de cellule.** Mesuré : quand une cellule Rust se termine par un bloc `for … { … }` sans point-virgule, evcxr affiche la valeur unité `()` sur une ligne de sortie en plus (3 caractères de trop, cellules 1, 3 et 5). Le jumeau termine donc chaque cellule par `;` après son bloc.

**Les exercices restent des stubs** qui renvoient `None` (`Option<String>`, `Option<bool>`) et impriment la phrase de la source ; aucune fonction n'est inventée.

**Le bras d'erreur de `Regex::new` — la forme attendue.** Le motif est une constante du carnet : le bras d'erreur est impossible. Il ne s'écrit ni `panic!`, ni `assert!(false, …)`, ni `unwrap()`, ni `loop { match … break … }`. Forme attendue pour la cellule 1 (`motif_base`), la cellule 3 (`motif_presence`) et la cellule 5 (`motif_5_avant_7`) :

```rust
let motif_base = Regex::new(r"[1-9]{9}").ok();
if let Some(motif_base) = motif_base {
    // les impressions qui utilisent le motif, for ligne in &lignes { … }; compris
};
```

soit `Regex::new(...).ok()` (ou `Regex::new(&format!(…)).ok()`) suivi de `if let Some(nom) = nom { … };` autour des impressions qui se servent du motif ; le bloc est vide quand le motif est `None`. Les sorties du cas valide ne changent pas.

**Le commentaire `TODO` de la cellule 9** perd la graphie Python : `// TODO : renvoyer true si et seulement si a precede b dans la ligne.` (`True` devient `true` ; la cellule 8 garde son commentaire tel quel).

## Amorce du spécifieur — EXÉCUTÉE le 01/01 sur le siège ai-01

Cellules écrites puis exécutées **avant** la publication, sous le noyau `rust` (evcxr), dans un noyau neuf, avec la crate `fancy-regex` 0.21.0 (compilation mesurée : 17,8 s pour la cellule 1, les suivantes 0,6 à 1,6 s ; `memchr` compile au premier appel).

**Résultat : les cinq cellules de code comparées sont identiques, caractère pour caractère, aux sorties commitées de la source** (comparaison sur le flux imprimé de chaque cellule) :

| Cellule | Verdict | Caractères rust / source | Lignes | Durée |
|---|---|---|---|---|
| 1 | IDENTIQUE | 160 / 160 | 7 | 17,8 s (compilation de la crate) |
| 3 | IDENTIQUE | 254 / 254 | 8 | 1,6 s |
| 5 | IDENTIQUE | 226 / 226 | 7 | 1,2 s |
| 8 | IDENTIQUE | 23 / 23 | 1 | 0,7 s |
| 9 | IDENTIQUE | 23 / 23 | 1 | 0,7 s |

## Le contrôle du coordinateur — EXÉCUTÉ le 01/01

**Changer une entrée du carnet Python ET du portage, et vérifier que les deux sorties bougent de la même façon.**

Entrée changée : dans la cellule 1, la ligne candidate `"12345678"` (trop courte) devient `"123456789"` — une ligne valide de plus dans les six.

Contrôle exécuté le 01/01 sur le siège ai-01, la source Python rejouée dans un noyau `python3` neuf, le portage dans un noyau `rust` neuf :

- la ligne « 12345678 » passe de `False` à `True` en cellule 1 (même chose côté Rust) ;
- la cellule 3 la passe aussi de `False` à `True` des deux côtés, les cinq autres lignes ne bougent pas ;
- la cellule 5 passe cette ligne de `0 | False` à `1 | True` des deux côtés ;
- les trois sorties changées sont **identiques à l'octet** des deux côtés (cellule 1 : 159 / 159 caractères, cellule 3 : 253 / 253, cellule 5 : 225 / 225) ;
- les cellules 8 et 9 ne bougent pas.

## Acceptation

- **Structure.** Mêmes cellules que la source, mêmes indices, mêmes types (le portage n'ajoute ni ne retire de cellule : 11 cellules, code en 1, 3, 5, 8, 9). Les fonctions gardent le nom de la source et l'ordre de ses paramètres :
  - `motif_presence_symboles(symboles: &str) -> Option<String>` (cellule 8, stub `None`) ;
  - `accepte_ordre(ligne: &str, a: &str, b: &str) -> Option<bool>` (cellule 9, stub `None`).
- **Une seule dépendance** : `:dep fancy-regex = "=0.21.0"`, en tête de la cellule 1, une seule fois ; aucune autre crate, aucun pont Python, aucun accès disque, aucune horloge, aucun réseau.
- **Aucune constante recopiée d'une sortie Python.** Les seules données recopiées de la source sont ses **entrées** : les six lignes candidates (`"534678912"`, `"987654321"`, `"123456789"`, `"123456788"`, `"12345678"`, `"123456780"`), l'alphabet `"123456789"`, les motifs (`[1-9]{9}`, `(?=.*d)`, `(?=.*5.*7)`), les phrases d'exercice imprimées et les en-têtes de tableau — toutes comparées à la source **par script** avant la livraison. Les tableaux imprimés (True/False, 1/0) sont des **sorties** : calculés par les motifs, jamais recopiés.
- **Assertions.** La source n'a pas d'assertion d'exécution : le jumeau n'en ajoute pas (aucun `assert!`). Aucun littéral figé, aucune expression comparée à elle-même.
- **Prose.** Les six cellules markdown sont reprises **intégralement**, aux exceptions documentées ci-dessous ; aucune autre reformulation ; **aucune API Python dans la prose ni dans un commentaire** (ni `` `re` ``, ni `re.compile`, ni `fullmatch`, ni `return None`).
- **Registre des jumeaux Rust (règle du coordinateur du 30/12).** Aucune fiche de paire n'existe (mesuré) : la PR de livraison crée la **fiche de paire** par la clé `rust:` — `python scripts/notebook_tools/rust_twin_registry.py write --rust MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb --note "<phrase mesurée>"` — puis l'**attestation de parité** première main (`scripts/notebook_tools/check_twin_parity.py --update --pair "<nom>" --by <lane>`), **après** le commit du carnet (l'outil compare au blob de HEAD), puis l'entrée `rust_conformance.d/resharp-01-introduction.yaml` avec **une mesure par cellule comparée** (cinq).
- **Lien entrant.** La cellule markdown 0 de la **source** garde son texte et gagne, à la fin (après une ligne vide), la ligne « **Jumeau Rust** : [Resharp-01-Introduction-Rust](Resharp-01-Introduction-Rust.ipynb). » — la source n'a pas de ligne de navigation, c'est cette ligne qui porte le lien. La cellule 0 du **jumeau** reprend celle de la source avec les exceptions 1 à 4 ci-dessous et se termine par « **Jumeau Python** : [Resharp-01-Introduction-Python](Resharp-01-Introduction-Python.ipynb). » (à la place de la ligne « **Jumeau Rust** »). Dans le `README.md` du dossier, la ligne 17 (tableau) reçoit ` · [jumeau Rust](Resharp-01-Introduction-Rust.ipynb)` après le lien de la page (forme mesurée sur une ligne de tableau : `[page](…-Python.ipynb) · [jumeau Rust](…-Rust.ipynb)`) ; les lignes 56 et 60, qui décrivent la page Python, ne changent pas.
- **Exécution intégrale** sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent. Aucun `panic!`, `assert!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, ni `unwrap()`/`expect()` : le bras d'erreur de `Regex::new` est traité par une valeur neutre (`Option<Regex>` puis `if let Some`, voir « Le bras d'erreur de `Regex::new` »). Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Prose — les exceptions, numérotées

Les six cellules markdown du jumeau recopient celles de la source **mot pour mot** (retours de ligne compris), sauf ces membres de phrase, remplacés littéralement :

1. **Cellule 0**, trois membres de phrase et la dernière ligne :
   - « il traduit, en Python pur, les constructions » devient « il traduit, en Rust avec la crate `fancy-regex`, les constructions » ;
   - « — la même reconnaissance traduite par des assertions d'anticipation avec `re`. » devient « — la même reconnaissance traduite par des assertions d'anticipation. » ;
   - « y compris les exercices (stubs `return None`). Aucun hasard, aucune dépendance au-delà de la bibliothèque standard. » devient « y compris les exercices (stubs `None`). Aucun hasard, aucune dépendance au-delà de la crate standard et de la crate `fancy-regex`. » ;
   - à la fin de la cellule, la ligne « **Jumeau Python** : [Resharp-01-Introduction-Python](Resharp-01-Introduction-Python.ipynb). » (voir « Lien entrant »).
2. **Cellule 2** : « La cellule suivante traduit cette conjonction dans `re` par des **assertions d'anticipation** : » devient « La cellule suivante traduit cette conjonction avec les **assertions d'anticipation** de `fancy-regex` : ».
3. **Cellule 4** : « En Python, ce dixième terme se traduit comme les neuf autres, par une assertion d'anticipation : » devient « En Rust, ce dixième terme se traduit comme les neuf autres, par une assertion d'anticipation : ».
4. **Cellule 6** : « En Python, `(?=.*5.*7)` n'est rien d'autre que la traduction de ce dixième terme » devient « En Rust, `(?=.*5.*7)` n'est rien d'autre que la traduction de ce dixième terme ».
5. **Cellule 7**, deux mots : « (`return None`) » devient « (`None`) » ; « qui renvoie `True` si et seulement si » devient « qui renvoie `true` si et seulement si ».
6. **Cellule 10**, trois membres de phrase : « se traduit en Python par des assertions d'anticipation indépendantes » devient « se traduit en Rust par des assertions d'anticipation indépendantes » ; « traduit en Python par `(?=.*5.*7)` » devient « traduit en Rust par `(?=.*5.*7)` » ; « Ce carnet est l'accueil Python de l'arc RE-sharp » devient « Ce carnet est l'accueil Rust de l'arc RE-sharp ».

Aucun autre mot n'est changé, de part ni d'autre : les titres, les termes `RE#`, `RE-sharp`, `lookarounds`, `pigeonhole`, les motifs entre accents graves et les noms des carnets cités restent tels quels.

## Tolerances

La page n'imprime que des chaînes et des booléens mis en forme (`True`/`False`, `1`/`0`) : **aucune tolérance numérique**. Chaque ligne imprimée se compare à l'octet près, espaces compris.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 1 | les sept lignes — 160 caractères | aucune | la sortie committée de la cellule 1, à l'octet près |
| 3 | les huit lignes — 254 caractères | aucune | la sortie committée de la cellule 3, à l'octet près |
| 5 | les sept lignes — 226 caractères | aucune | la sortie committée de la cellule 5, à l'octet près |
| 8 | la ligne — 23 caractères | aucune | la sortie committée de la cellule 8, à l'octet près |
| 9 | la ligne — 23 caractères | aucune | la sortie committée de la cellule 9, à l'octet près |

Les six cellules markdown sont reprises mot pour mot, aux exceptions documentées dans « Prose » ; elles ne sont pas des cellules de code et ne portent donc aucune tolérance.

## Interdits

- **Aucune API Python dans la prose ni dans un commentaire** : ni `re`, ni `re.compile`, ni `fullmatch`, ni `return None`, ni le nom d'une fonction de la bibliothèque standard de la source. La prose et les commentaires nomment des objets Rust ; aucun identifiant cité n'est absent du code (les noms de la source gardés sont les fonctions des exercices).
- **Une seule dépendance** : `fancy-regex` 0.21.0 ; la crate `regex` n'est **pas** une dépendance du jumeau (elle refuse les assertions d'anticipation, la page les utilise).
- **Interdits dans le code** : `panic!`, `assert!` (y compris `assert!(false, …)` et `debug_assert!`), `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, `unwrap()`, `expect()`.
- **Aucune assertion ajoutée** : la source n'en a pas ; le bras `Err` de `Regex::new` rend une valeur neutre, jamais `assert!(false, …)`.
- **Parité.** Le carnet ne parle pas de sa vérification : ni numéro de cellule de la source, ni « comme en Python ».
- **Annexes de vérification.** Le carnet livré ne porte aucun élément de sa propre vérification : ni tableau d'empreintes par cellule, ni section « source / livrable », ni liste de conformité.
- **Prose.** Reprise mot pour mot aux exceptions 1 à 6 de « Prose » ; aucune autre reformulation.

---

*Spécification écrite à la main le 01/01 par la lane `myia-ai-01:vllm`. Les faits cités sont mesurés sur `origin/main` = `c737cc7f9a5b` (arbre lu le 01/01 09:05Z) ; la source est le blob `2844f57212e6` (dernier commit `e6ba2104da`, 31/12) ; le README du dossier est le blob `43d4b1208057`. L'amorce (09:05Z) et le contrôle (09:06Z) ont été exécutés le 01/01 sur le siège ai-01, noyau `rust` (evcxr), crate `fancy-regex` 0.21.0 seule, puis rejoués par la lane indépendamment de l'agent qui les avait produits.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
