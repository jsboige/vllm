[SPEC-DRAFT] Parité Rust : RAG-04b-Tokenisateurs-Compares (les tokeniseurs comparés sur les mêmes textes)
Grain: portage-rust/RAG -- lane myia-ai-01:vllm

Parent : #36458

## Objet

- Source Python : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-Python.ipynb` (37 cellules, 14 code)
- Cible Rust : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `# Corpus français borné et reproductible : les mêmes fables que le 04.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 6 | `# WordPiece : la même boucle, le critère change — cohésion freq(ab)/(freq(a)*freq(b)).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `# Mêmes mots, deux découpages : le critère change la forme des fragments.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 11 | `# Unigram simplifié mais fidèle : Viterbi + EM + élagage par usage.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 13 | `# Trois familles, mêmes mots : la forme des fragments diverge.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 16 | `# La facture complète : vocabulaire, tokens, tokens/mot, chunks @ 128.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 18 | `# Graphique du comparatif (output PNG committé, C.2).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 20 | `# La bibliothèque réelle entraîne WordPiece et Unigram sur le MÊME corpus.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 22 | `# Les tokenizers de modèles réels : le WordPiece anglais de DistilBERT, le BPE de Qwen.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 25 | `# Le même contenu en trois langues, deux compteurs, la facture.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 27 | `# Graphique : tokens par mot, par langue et par tokenizer (output PNG committé, C.2).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 30 | `# Exercice 1 — WordPiece vs BPE sur votre corpus : une fusion que la cohésion fait plus tôt ?` | exercice | stub compilable // TODO etudiant |
| 32 | `# Exercice 2 — tokens/mot de l'Unigram pour TARGET_VOCAB = 60, 75, 93, 110, 130 : où est le genou ?` | exercice | stub compilable // TODO etudiant |
| 34 | `# Exercice 3 — L'allemand au banc : prédire le classement, puis vérifier les deux compteurs.` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : les cellules 18, 27 tracent (sortie `image/*` d'une cellule exécutée, ou `plt.` dans le code d'une cellule non exécutée) ; chaque figure est restituée en SVG écrit à la main et affiché par `println!("EVCXR_BEGIN_CONTENT image/svg+xml\n{}\nEVCXR_END_CONTENT", svg);` (un `execute_result`, jamais un SVG imprimé comme texte). evcxr émet les blocs de contenu d'une cellule en UN `execute_result` après tout son texte imprimé : la figure suit le texte de sa cellule, et un seul bloc par cellule (deux blocs fusionnent, le SVG masque l'autre au rendu) ; les valeurs qu'elle trace se lisent dans la figure (graduations chiffrées, étiquettes `<text>`) ; la cellule n'ajoute aucune ligne imprimée à celles de la source.
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.
## Rectifications exigées (01/01 — constats du critique sur le premier passage)

Les indices sont ceux du carnet source, à partir de 0. Chaque point est un refus mesuré du premier passage : le livrable qui l'ignore est refusé de nouveau.

1. **Notes qui précèdent les cellules 20, 22 et 25 (cellules 19, 21 et 24).** Le jumeau Rust n'appelle ni la bibliothèque de tokenization ni celle des modèles. Les colonnes et lignes de sortie qui en viennent (« lib WP », « lib UG », « DistilBERT », « Qwen ») sont reprises telles quelles du jumeau Python, comme relevé cité ; la note markdown qui PRÉCÈDE chaque cellule le dit en une phrase explicite — pas celle qui suit. Les trois colonnes des jouets (BPE, WordPiece, Unigram) sont recalculées par le code Rust. Sorties identiques à la source, ligne à ligne.
2. **Cellules 29, 31 et 33 (énoncés) et 30, 32 et 34 (stubs).** Les indices sont écrits en Rust compilable, avec les signatures EFFECTIVES des fonctions de ce carnet (types des arguments, paramètre de fréquences) ; aucune syntaxe Python, aucun appel à un tokenizer de modèle. Dans les énoncés, l'appel se fait avec la syntaxe du jumeau (`&vos_mots` quand la fonction prend `&[String]`) ; là où la source fait chercher un mot dans le vocabulaire d'un modèle, l'énoncé du jumeau le fait chercher dans le vocabulaire du jouet. Les consignes de la source sont conservées, sans indice ajouté.
3. **Cellule 31.** Remplace « comme la cellule du 04 §6 » par un renvoi didactique interne (le nom de la section), sans numéro de cellule.

## Rectifications exigées (01/01, second passage — constats du critique)

Les indices sont ceux du carnet source, à partir de 0.

1. **Cellules 20, 22 et 25 — la bibliothèque `tokenizers` et les tokenizers de modèles réels.** Ces cellules entraînent la bibliothèque `tokenizers` et lisent les vocabulaires de DistilBERT et de Qwen : le jumeau Rust, en bibliothèque standard seule, ne peut ni les entraîner ni les lire. Ces trois cellules sont à contrat d'invariants dans le tableau `## Tolerances` (le texte de leur côté Rust n'est pas comparé) ; le jumeau y calcule et imprime les variantes « jouet » (BPE, WordPiece, Unigram) et cite les vocabulaires réels dans la note markdown qui précède la cellule.

## Rectifications exigées (01/01, troisième passage — constats du critique, 17:47:56Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage REMPLACE le point 1 du premier passage : les colonnes et lignes de la bibliothèque réelle ne sont PAS reprises dans les sorties, et « sorties identiques à la source, ligne à ligne » n'a plus cours pour les cellules 20, 22 et 25. Il confirme le second passage et le précise cellule par cellule.

1. **Aucune donnée de la bibliothèque réelle n'est IMPRIMÉE par une cellule de code.** Ni colonne ni compteur « lib WP », « lib UG » ; ni pièce ni identifiant de DistilBERT ou de Qwen. Ces données vivent dans les notes markdown qui précèdent les cellules (19, 21 et 24), citées du jumeau Python et dites telles. Imprimer une constante recopiée de la sortie de la source est un refus.
2. **Cellule 20.** Le jumeau Rust imprime ce que donnent ses trois variantes jouet : l'en-tête, les colonnes « jouet BPE », « jouet WP », « jouet UG », puis le tableau des trois variantes jouet (nom, vocabulaire, tokens, tokens par mot). Les colonnes et les lignes « lib … » sont absentes.
3. **Cellule 22.** Le jumeau Rust imprime ce que donnent ses trois variantes jouet sur les quatre mots de la source (corbeau, dépourvue, chanté, strawberry). Les lignes « DistilBERT : … », « Qwen : … » et la colonne des identifiants Qwen sont absentes ; leurs valeurs sont dans la note 21.
4. **Cellule 25.** Le jumeau Rust imprime le tableau des trois langues recalculé pour ses trois variantes jouet : par langue, le nombre de mots et le taux de tokens par mot de chaque variante jouet. La colonne « Qwen réel » et le surcoût qui en dépend sont absents ; les trois comptes de la source (13, 14, 14) sont cités dans la note 24.
5. **Cellule 33 (énoncé) et son indice.** L'objectif est formulé pour les variantes jouet, jamais « pour le Qwen réel ». L'indice fait vérifier qu'un mot est une pièce ENTIÈRE du tokenizer jouet : l'encodage du mot vaut exactement la liste d'une pièce (par exemple `["Schnabel"]`), et non la seule présence du mot comme moitié d'une fusion.
6. **Cellule 11 — largeur des champs.** La source écrit `f"{piece!r:<10}usage {c}"` : la pièce est calée à gauche sur 10 caractères, donc 7 espaces avant « usage » pour une pièce de 3 caractères comme `'r'`. En Rust : `println!("  {:<10}usage {}", format!("'{}'", piece), c)` — largeur 10, pas 11. Compte les espaces de chaque ligne sur la sortie stockée de la source ; une ligne qui diffère d'un espace est un refus.
7. **Cellules 18 et 27 (figures) — commentaires.** Le commentaire de chaque cellule décrit ce qu'elle produit : un SVG écrit à la main, publié par `EVCXR_BEGIN_CONTENT image/svg+xml`. Il ne dit plus « output PNG committé, C.2 ». L'annexe des empreintes est calculée sur une exécution réelle du carnet : elle n'annonce aucune empreinte identique que le code ne produit pas.

## Rectifications exigées (01/01, quatrième passage — constats du critique, 18:06:25Z)

Les indices sont ceux du carnet source, à partir de 0. Ce verdict est tombé sur un carnet construit avec la spec d'avant le troisième passage (les cellules 20, 22 et 25 y imprimaient le relevé cité). Il vaut pour le carnet que le troisième passage demande.

1. **Cellules 21 et 26 — « Lecture chiffrée ».** Aucun chiffre de la prose de la source n'est retiré, et les titres gardent « chiffrée » : « UG 812 < BPE 871 < WP 979 », les taux de WordPiece et d'Unigram (3,274 contre 3,676 ; 2,716 contre 2,843), les comptes et surcoûts de la lecture finale (13 contre 30, ×2,31 ; 14 contre 35, ×2,50 ; 14 contre 36, ×2,57), « ~1,1 token/mot » et le vocabulaire de 248 044 pièces. Un chiffre de la bibliothèque réelle ou de Qwen est dit « cité » : il se lit dans la note 19, 21 ou 24 ; un chiffre des variantes jouet se lit dans la sortie de la cellule 20, 22 ou 25.
2. **Cellule 25 — les comptes de tokens.** Ce point complète le point 4 du troisième passage : le tableau des trois langues imprime, par langue, le nombre de mots, puis pour chaque variante jouet le nombre de tokens et le taux de tokens par mot ; les nombres que la lecture chiffrée cite pour le jouet s'y lisent.
3. **Note 24.** Elle décrit la cellule 25 qui suit, telle que le troisième passage la définit : les trois variantes jouet recalculées, par langue ; les trois comptes de la source (13, 14, 14) cités. Elle n'annonce rien que la cellule n'imprime pas.
4. **Note 21.** Elle décrit la cellule 22 qui suit : les trois variantes jouet sur les quatre mots (corbeau, dépourvue, chanté, strawberry), puis le relevé cité de DistilBERT et de Qwen (lignes de vocabulaire et découpages en littéraux).
5. **Cellule 0.** Aucun lien du carnet vers lui-même : la navigation garde les liens de la source (dont « Version C# »), sans « Version Rust ».
6. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule markdown** (porte `prose-counts` du dépôt, qui a arrêté un jumeau de la série Grothendieck le 01/01 à 18:05Z).


## Rectifications exigées (01/01, cinquième passage — constats du critique, 20:30:52Z)

Les indices sont ceux du carnet source, à partir de 0. Ce passage corrige quatre refus **majeurs**
portés sur le carnet construit avec la spec du quatrième passage ; il **précise** le point 1 de ce
quatrième passage (la lecture chiffrée) et **confirme** ses points 2 à 6.

0. **Règle générale — un chiffre cité est cité au chiffre près.** Une note markdown ne remplace
   jamais un nombre de la source par une formulation qualitative (« les taux cités sont
   inférieurs », « ~1,1 token/mot », « environ ») ni par un arrondi. Le nombre de la source est
   écrit tel quel, avec ses décimales, ses virgules décimales et son unité (« tokens/mot »).
   Un compte, un taux, un surcoût ou une plage de la prose source **reste dans la note** ; il
   n'est ni retiré, ni résumé, ni arrondi.

1. **Note 21 (lecture chiffrée de WordPiece et d'Unigram).** Elle doit contenir, écrits au
   chiffre près, les deux taux de la source : « 3,274 contre 3,676 » pour WordPiece et
   « 2,716 contre 2,843 » pour Unigram. La formulation « les taux cités … sont inférieurs » est
   un refus : elle supprime les deux nombres. Les trois comptes déjà conservés (812, 979 et 871
   tokens) restent dans la note, à côté des deux taux.

2. **Note 26 (lecture chiffrée finale).** Elle doit contenir la plage du taux de Qwen
   « 1,08-1,17 tokens/mot » — et non « ~1,1 token/mot », qui est un arrondi — ainsi que les trois
   surcoûts avec leurs comptes : « 13 contre 30, ×2,31 », « 14 contre 35, ×2,50 » et
   « 14 contre 36, ×2,57 ». Les trois comptes (13, 14, 14) sont conservés ; les trois
   multiplicateurs aussi.

3. **Cellule 11 — la largeur des champs est 10.** La source écrit `f"{piece!r:<10}usage {c}"` : la
   pièce est calée à gauche sur **10** caractères, donc **sept** espaces avant « usage » pour une
   pièce de trois caractères comme `'r'`. Le code Rust doit être
   `println!("  {:<10}usage {}", format!("'{}'", piece), c)` — largeur 10, **pas 11** ; la largeur 11
   ajoute une espace et fait diverger chaque ligne de la sortie stockée. L'annexe des empreintes
   est calculée sur une exécution réelle : elle n'annonce aucune empreinte identique à celle de
   la source, et elle ne contredit pas la largeur imposée.

4. **Note 35 — le commentaire de fidélité est retiré.** La phrase « Ce carnet rejoue le même fil
   pédagogique que le jumeau Python » doit disparaître : la prose du carnet ne parle ni du
   jumeau Python, ni de la parité, ni de la vérification (« comme en Python », « le jumeau
   Python », « registre de conformité » sont interdits). Aucune note, aucun commentaire et
   aucune cellule de ce carnet ne mentionne le carnet Python ; la note 35 décrit ce que la
   cellule 35 fait, comme les autres notes décrivent la cellule qui les suit.


## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 20 | tableau des pieces de la bibliotheque `tokenizers` (vocabulaires WordPiece et Unigram entraines sur le corpus) | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas la bibliothèque `tokenizers` | invariants, pas le commité : le jumeau Rust imprime ce que donnent les trois variantes jouet (BPE, WordPiece, Unigram) calculées par le carnet ; aucune colonne ni aucun compteur de la bibliothèque réelle n'est imprimé |
| 22 | tokenizers reels de DistilBERT et de Qwen (vocabulaires et pieces) | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas les tokenizers réels | invariants, pas le commité : le jumeau Rust imprime ce que donnent les trois variantes jouet sur les quatre mots de la source (corbeau, dépourvue, chanté, strawberry) ; les valeurs de DistilBERT et de Qwen sont citées dans la note markdown qui précède la cellule, jamais imprimées |
| 25 | colonne « Qwen reel » du tableau des taux de tokens par mot | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas le tokenizer Qwen | invariants, pas le commité : le jumeau Rust imprime le tableau des trois langues recalculé pour les trois variantes jouet (BPE, WordPiece, Unigram) ; la colonne « Qwen réel » est absente de la sortie Rust et ses trois comptes (13, 14, 14) sont cités dans la note markdown qui précède la cellule |

Dépendances mesurées : collections, logging, math, matplotlib, matplotlib.pyplot, re, tokenizers, transformers, transformers.utils

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `66cf5fd7153a` (arbre `origin/main` = `c3c7ece3af`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
