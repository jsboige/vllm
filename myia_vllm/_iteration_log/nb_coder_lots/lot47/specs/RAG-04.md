[SPEC-DRAFT] Parité Rust : RAG-04-Tokenisation-From-Scratch (le byte-pair encoding écrit puis comparé)
Grain: portage-rust/RAG -- lane myia-ai-01:vllm

Parent : #36458

## Objet

- Source Python : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-Python.ipynb` (46 cellules, 15 code)
- Cible Rust : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `# Corpus français borné et reproductible : fables de La Fontaine (domaine public).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 6 | `# Les deux extrêmes : vocabulaire et longueur de séquence.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 9 | `# Entraînement BPE : on répète « compter les paires, fusionner la plus fréquente ».` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `# Encodeur/décodeur BPE : applique les fusions dans l'ordre appris.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `# Courbe du compromis : tokens/texte en fonction de la taille du vocabulaire.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 17 | `# Graphique du compromis (output PNG committé, C.2).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 20 | `# Le tokenizer réel de la stack (même famille BPE que le service, disponible en local).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 23 | `# Impact du choix de tokenizer sur le nombre de chunks à budget fixe.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 26 | `# Cas pathologiques : nombres, accents, inconnus, et le comptage de lettres.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 30 | `# Exercice 1 — BPE ré-entraîné sur un autre corpus français : un rapport financier (texte écrit pour l'exercice).` | exemple résolu | porté entièrement (PAS un stub) |
| 33 | `# Exercice 1 — Ré-entraîner le BPE sur des préfixes du corpus (WORDS[:k]) et mesurer` | exercice | stub compilable // TODO etudiant |
| 35 | `# Exercice 2 — « 3.14 » contre « 3,14 » avec le tokenizer Qwen.` | exemple résolu | porté entièrement (PAS un stub) |
| 38 | `# Exercice 2 — Encoder les mots accentués des fables sous trois formes (tel quel,` | exercice | stub compilable // TODO etudiant |
| 40 | `# Exercice 3 — Budget de contexte pour un document d'environ 1000 mots, chunks de 256 tokens.` | exemple résolu | porté entièrement (PAS un stub) |
| 43 | `# Exercice 3 — Découper le document de 1000 mots en chunks de 256 tokens qui se` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la cellule 17 trace (sortie `image/*` d'une cellule exécutée, ou `plt.` dans le code d'une cellule non exécutée) ; chaque figure est restituée en SVG écrit à la main et affiché par `println!("EVCXR_BEGIN_CONTENT image/svg+xml\n{}\nEVCXR_END_CONTENT", svg);` (un `execute_result`, jamais un SVG imprimé comme texte). evcxr émet les blocs de contenu d'une cellule en UN `execute_result` après tout son texte imprimé : la figure suit le texte de sa cellule, et un seul bloc par cellule (deux blocs fusionnent, le SVG masque l'autre au rendu) ; les valeurs qu'elle trace se lisent dans la figure (graduations chiffrées, étiquettes `<text>`) ; la cellule n'ajoute aucune ligne imprimée à celles de la source.
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.
## Rectifications exigées (01/01 — constats du critique sur le premier passage)

Les indices sont ceux du carnet source, à partir de 0. Chaque point est un refus mesuré du premier passage : le livrable qui l'ignore est refusé de nouveau.

1. **Cellule 35 — « 3.14 » contre « 3,14 ».** Sortie identique à la source, caractère par caractère : le booléen s'écrit « True », comme dans la source, jamais « true » (imprime une chaîne littérale). Les identifiants et morceaux du tokenizer Qwen sont des données citées : la note markdown qui précède la cellule le dit en une phrase. Aucune assertion qui revalide le tableau cité contre lui-même (longueur de la liste, appartenance d'un identifiant, concaténation des morceaux) : retire-les, ou contrôle une propriété du BPE jouet recalculé dans ce carnet.
2. **Cellule 40 — exercice du budget de chunks.** Les nombres du tokenizer Qwen sont cités et ne servent qu'à l'affichage ; aucune assertion ne les utilise. Les assertions portent sur le BPE recalculé dans ce carnet.
3. **Cellule 17 — figure.** Le SVG porte en `<text>` les couples (fusions, tokens moyens) d'un échantillon régulier et les deux extrêmes ; aucune ligne sur stdout (la source n'en imprime pas) ; au moins une valeur retrouvée par une seconde voie.
4. **Cellules 20 et 23 — tokenizer réel.** Le jumeau Rust ne charge aucun tokenizer : les lignes « Qwen (réel) » reprennent le relevé du jumeau Python, telles quelles, et sont dites citées dans la note markdown qui précède chaque cellule. Tout le reste est recalculé. Sortie identique à la source, ligne à ligne.

## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 40 — la section « (2) Mesure ».** Cette section compte les chunks d'un document de 1000 mots tokenisé par le vrai tokenizer Qwen : le jumeau Rust, en bibliothèque standard seule, n'a pas ce tokenizer. La cellule 40 est déclarée non comparable dans le tableau `## Tolerances` ; le jumeau y calcule et imprime la section « (1) Estimation au papier » (son propre BPE jouet) et cite les valeurs mesurées dans la note markdown qui précède la cellule.

## Rectifications exigées (01/01, troisième passage — constats du critique, 16:22:07Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage complète les deux précédents et tranche entre eux : sur la cellule 40, c'est lui qui fait foi.

1. **Cellule 40 — la seule section « (1) Estimation au papier ».** Le jumeau Rust imprime cette seule section, calculée par son BPE jouet. La section « (2) Mesure » est OMISE : aucune ligne « (2) Mesure », « Qwen 1397 », « 6 chunks », « 1.397 tokens/mot » n'est imprimée ; ses valeurs sont citées dans la note markdown qui précède la cellule, comme données du jumeau Python. La cellule est déclarée sans côté Rust dans le tableau `## Tolerances` : son texte n'est pas comparé à celui de la source.
2. **Cellule 40 — le contrôle du document n'est pas circulaire.** `DOC` est construit avec `WORDS.iter().cycle().take(1000)` : un contrôle qui compare `DOC.len()` à cette même expression, ou `DOC` au même itérateur, ne prouve rien. Vérifie la longueur par une autre voie (le quotient et le reste de la division de 1000 par `WORDS.len()`) et contrôle le préfixe répété par un recomptage.
3. **Cellule 17 — la seconde voie est une autre voie.** Au moins une valeur de la courbe est recalculée SANS appeler `avg_tokens_per_word` : un comptage direct des symboles du BPE sur un sous-ensemble, ou une relation fermée vérifiable. Un recalcul par la fonction même qui a produit `curve` est circulaire : refusé.
4. **Cellule 32 — énoncé et indices en Rust.** Les appels sont écrits avec la syntaxe et les signatures EFFECTIVES du carnet (`train_bpe(&WORDS, 18)` ; un `HashSet` là où la source écrit `set(...)`) ; aucune syntaxe Python.
5. **Cellule 37 — énoncé et indices en Rust, bibliothèque standard seule.** `mot.upper()`, `unicodedata.normalize('NFD', mot)`, `unicodedata.combining(c)`, `qwen.decode(qwen.encode(x))` sont des appels Python : les trois formes et la procédure de suppression des accents sont reformulées avec ce que le carnet Rust définit lui-même (une table des lettres accentuées du corpus, une fonction de normalisation écrite ici), sans aucun nom d'API Python.
6. **Cellule 42 — indices valables pour le livrable.** Aucun découpage de liste à la Python : en Rust, une tranche bornée (`&tokens[i..(i + TAILLE).min(tokens.len())]`). Dans le livrable, `tok_bpe` est un NOMBRE de tokens (compté par le BPE jouet) et `tok_qwen` le relevé cité : l'exercice travaille sur les listes de tokens que le carnet Rust produit réellement (celles du BPE jouet), jamais sur une liste de tokens Qwen, qui n'existe pas ici.

## Rectifications exigées (01/01, quatrième passage — porte `rust-figures`, 18:53:13Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage ne corrige pas le fond de la cellule 17 : il corrige sa mise en page, refusée par une porte du dépôt.

1. **Cellule 17 — les deux textes de la figure ne se chevauchent pas.** La porte `rust-figures` a refusé la page : « cellule 17 : les textes « Compromis : plus de vocabulaire = moins » et « 0: 5.391 » se chevauchent ; espace-les ». L'annotation du compromis est écrite DANS la zone des graduations. Elle doit être placée HORS de cette zone : soit au moins **26 px** au-dessus du texte le plus proche (une graduation ou un libellé), soit dans un bandeau au-dessus du cadre de la figure. Les couples (fusions, tokens moyens) tracés restent inchangés, les valeurs reprises dans la figure restent les mêmes, et la seconde voie exigée au troisième passage (une valeur de la courbe recalculée sans `avg_tokens_per_word`) reste exigée.

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 40 | section « (2) Mesure » : chunks d'un document tokenise par le vrai tokenizer Qwen | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas le tokenizer Qwen | invariants, pas le commité : le jumeau Rust imprime la seule section « (1) Estimation au papier », calculée par son BPE jouet ; la section « (2) Mesure » est omise et ses valeurs sont citées dans la note markdown qui précède la cellule |

Dépendances mesurées : collections, matplotlib, matplotlib.pyplot, numpy, re, transformers

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `47131bb2af5c` (arbre `origin/main` = `c3c7ece3af`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
