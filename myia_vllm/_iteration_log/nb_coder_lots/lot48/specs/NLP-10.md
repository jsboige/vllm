[SPEC-DRAFT] Parité Rust : NLP-10-Classement-Texte-NaiveBayes-FromScratch (classifieur naïf de Bayes écrit à la main, score hors échantillon, effet du lissage)
Grain: portage-rust/NLP -- lane myia-ai-01:vllm

Parent : #36499

## Objet



- Source Python : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb` (27 cellules, 9 code)
- Cible Rust : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 1 | `import re` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 3 | `def tokeniser(texte):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 5 | `def entrainer_nb(corpus, vocab, alpha=1.0):` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 7 | `# --- Precision out-of-sample MESUREE (le resultat) ---` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 10 | `# Exercice 1 — Le variant Bernoulli (presence / absence)` | exercice | stub compilable // TODO etudiant |
| 12 | `from sklearn.feature_extraction.text import CountVectorizer` | préambule | cellule non comparee : le jumeau Rust n a pas scikit-learn, il n imprime que le score from-scratch |
| 15 | `# Exercice 2 — Expliquer une prediction` | exercice | stub compilable // TODO etudiant |
| 17 | `all_test = [(t, c) for c in CATEGORIES for t in test_docs[c]]` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 20 | `# Exercice 3 — Les mots vides` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Sans équivalent std (mesuré) : scikit-learn (cellules 3, 12). Le jumeau en fait une réimplémentation fidèle de ce que la source calcule, jamais une substitution par une autre méthode ; la formule réimplémentée est écrite dans le carnet.
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/NLP/` : `NLP-06-Recherche-Information-TFIDF-BM25-Rust.ipynb`, `NLP-07-Vecteurs-de-Mots-Coocc-PPMI-SVD-Rust.ipynb`, `NLP-08-Word2Vec-CBOW-SkipGram-Rust.ipynb`, `NLP-09-FastText-Subword-Vectors-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 à compléter ») : le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichee (None ou un nombre) ; il ne propose ni solution ni indice ajoute.
- Notation scientifique : si la source formate une valeur en `{:.6e}` (ou `%.6e`), le jumeau Rust doit imprimer exactement la mise en forme Python : la mantisse, la lettre `e`, le signe de l'exposant (`+` ou `-`), l'exposant sur deux chiffres (`2.997925e+08`, `1.054572e-34`). Le `{:e}` de Rust donne `2.997925e8` : il manque la lettre `e` dans le sens Python, le signe et le zéro de_padding de l'exposant — écris UN helper de mise en forme et appelle-le partout ; compare ta sortie à la sortie stockée de la source, ligne par ligne.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 12 | comparaison avec scikit-learn (CountVectorizer) et table des accords entre les deux predicteurs | cellule non comparable cote Rust : la bibliotheque n existe pas en bibliotheque standard seule | non comparee : le jumeau Rust n a pas scikit-learn ; la cellule n est pas jugee |
Dépendances mesurées : math, re, sklearn.feature_extraction.text, sklearn.naive_bayes, statistics

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `da88b52ef8a1` (arbre `origin/main` = `0102d12fc5`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
