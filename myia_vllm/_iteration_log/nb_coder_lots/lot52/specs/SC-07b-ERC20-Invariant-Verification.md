[SPEC-DRAFT] SC-07b-ERC20-Invariant-Verification : portage C# (jumeau .net-csharp, BCL seule)

Cible : `MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-CSharp.ipynb`

Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

## Objet

Jumeau C# du carnet `SC-07b-ERC20-Invariant-Verification` : le pont narratif entre le contrat ERC-20 déployé par SC-7 (**observation** empirique de l'invariant) et le lac Lean `erc20_lean` (**garantie** formelle), sur l'invariant de conservation `Σ balances = totalSupply`. La page mesure : **16 cellules**, dont **6 cellules de code** (2, 4, 7, 11, 12, 14) et **10 cellules markdown** (0, 1, 3, 5, 6, 8, 9, 10, 13, 15).

**Racines importées, cellule par cellule** (mesuré) : **cellule 7 uniquement**, `import random` — bibliothèque standard Python, aucun équivalent NuGet à qualifier. Aucune autre cellule n'importe quoi que ce soit. La source ne trace **aucune figure**, ne lit **aucun fichier**, n'appelle **aucun service** et ne mesure **aucun temps** (mesuré, cellule par cellule) : les seules entrées exogènes sont les tirages aléatoires de la cellule 7.

**Difficulté propre de la page : le Monte-Carlo dont la sortie ne dépend pas de l'aléa.** La cellule 7 tire 10 000 transitions (`random.Random(seed)`, `seed=42`), mais les six valeurs qu'elle imprime — `n_trials`, `ops_per_trial`, `total_ops`, `violations_invariant`, `pire_solde`, `pire_ecart_totalSupply` — sont **déterminées par la structure des transitions**, pas par le tirage : `mint` crédite le solde *et* l'offre du même montant, `burn` les débite du même montant, `transfer` déplace la somme sans toucher à l'offre — l'invariant est préservé **par construction**, quelle que soit la suite tirée. **Mesuré** : neuf graines (`42`, `0`, `1`, `7`, `13`, `123`, `12345`, `999999`, `int.MaxValue`) rendent les six mêmes valeurs (`violations_invariant = 0`, `pire_solde = 0`, `pire_ecart_totalSupply = 0`). Le tirage **n'atteint donc aucun nombre imprimé** — la seule graine affichée (`42`) est la constante *passée* à la fonction, pas une valeur tirée : **la cellule 7 est comparée caractère par caractère**, et le jumeau C# peut employer le `Random` de la BCL avec n'importe quelle graine (celle de la source est conservée : 42).

**Seconde difficulté : la sémantique « copie sur écriture »** de l'état (`mint`, `burn` et `transfer` renvoient un **nouvel** état, l'ancien n'est jamais modifié) et les **deux gardes** (`solde src insuffisant`, `src != dst`), qui doivent être **lancées** en C# (`InvalidOperationException`) et non *affirmées* comme le `assert` Python — la cellule 7 les rattrape et les compte comme des *reverts silencieux*, pas comme des violations d'invariant. La cellule 2, elle, les joue sur des soldes suffisants.

**Cellules markdown modifiées — deux, listées une par une :**

- **cellule 0** (barre de navigation). La barre réelle de la page, mesurée, est : `**Navigation** : [<< Précédent : SC-7 (ERC-20 Token Standards)](./SC-07-Token-Standards-Python.ipynb) | [Retour au sommaire SmartContracts](../README.md) | [Suivant : SC-7c (ERC-20 Lean natif) >>](./SC-07c-ERC20-Lean.ipynb) | [jumeau Rust](SC-07b-ERC20-Invariant-Verification-Rust.ipynb)`. On **ajoute à la suite** ` | [jumeau C#](SC-07b-ERC20-Invariant-Verification-CSharp.ipynb)`, séparé par ` | `, dans la **même phrase**. On ajoute ensuite, sous la barre, la ligne de provenance `**Python — source du portage** : [SC-07b-ERC20-Invariant-Verification-Python.ipynb](SC-07b-ERC20-Invariant-Verification-Python.ipynb)` (forme mesurée sur le jumeau Rust de CETTE page, cellule 0). Le **jumeau Rust n'est pas dans le périmètre** : aucune de ses cellules n'est modifiée.
- **cellule 10** (« Exercices »). Deux constructions d'indexation de dictionnaire Python, `result["pire_solde"] >= 0` et `result["pire_ecart_totalSupply"] == 0` (indice 2 de l'exercice 2), sont réécrites en accès de propriétés C# : `resultatEtendu.PireSolde >= 0` et `resultatEtendu.PireEcartTotalSupply == 0`. La mention « votre garde `require(balance >= amount)` **côté Python** » devient « **côté C#** » (le carnet C# ne porte aucune garde Python). Le reste de la cellule 10 est repris mot pour mot : `IERC20`, `Invariant.lean`, `transfer_preserves_supply`, `sum_univ_split`, `ERC20/Ops.lean` sont des noms **Solidity** ou **Lean**, pas des API Python, et restent tels quels.

**Cellule 13** (« Exercice 3 ») : **aucune modification** — elle ne cite que des constructions Lean (`sum_univ_split`, `omega`, `ℕ`, `∧`) et des noms de fichiers.

**La mention « Pas de jumeau C# » est ABSENTE de cette page** (mesuré : recherche sur les 16 cellules) — il n'y a donc **rien à réécrire** de ce côté. Le carnet existe en Python, en Rust et, après ce portage, en C#.

**Liens sortants à ajouter (au codeur, hors du carnet)** : `README.md` du dossier `MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/`, **ligne 27** (mesurée) : `| 7 | [SC-07-Token-Standards-Python](…) | … | Licence | [Vérification ERC-20](SC-07b-ERC20-Invariant-Verification-Python.ipynb) · [jumeau Rust](SC-07b-ERC20-Invariant-Verification-Rust.ipynb) · [Lean natif](SC-07c-ERC20-Lean.ipynb) |` → ajouter ` · [jumeau C#](SC-07b-ERC20-Invariant-Verification-CSharp.ipynb)` **à la suite du lien du jumeau Rust**, dans la même phrase, une seule ligne ajoutée, rien déplacé.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 2 | `# Code 1.1 - Vérification empirique de l'invariant sur un mini-état ERC-20` | simulation + invariant | `record Erc20State(long[] Balances, long TotalSupply)` ; `InitialState`, `Mint`, `Burn`, `Transfer`, `AssertInvariant` (noms conservés) ; l'état est **copié** à chaque transition (les soldes ne sont jamais modifiés sur place) ; les deux gardes sont **lancées** (`InvalidOperationException`) ; `AssertInvariant` renvoie le booléen et l'imprime (`invariant = True`) ; **six lignes** de trace, identiques ; la dernière expression de la cellule vaut `true` — le noyau `.net-csharp` affiche `True`, comme l'`execute_result` de la source |
| 4 | `# Code 2.1 - Comparaison directe des signatures Solidity et Lean sur les 3 ops` | texte littéral | les **40 lignes**, verbatim ; les trois bandeaux sont `new string('=', 72)` (l'équivalent de `"=" * 72`) ; aucun caractère échappé, aucun accent ajouté, aucune traduction : ce sont des extraits **Solidity** et **Lean** cités |
| 7 | `# Code 3.1 - Monte-Carlo : "empirique" vs "formel" sur le MEME scenario` | Monte-Carlo | `Random` de la BCL (`new Random(42)`) ; tirage pondéré (mint 1, burn 1, transfer 4, transfer 4) et `NextInt64` pour les montants, avec la même borne **exclue** que `random.randrange` ; l'ordre et la suite des tirages sont **indifférents à la sortie** (mesuré, neuf graines) ; les **treize lignes** de sortie, identiques |
| 11 | `# Exercice 1 : contrat Solidity qui brise l'invariant Σ = totalSupply` | exercice | stub compilable `object? brokenErc20 = null;` + `// TODO etudiant` ; **une seule** ligne, `Exercice a completer : contrat BrokenERC20 vs garantie formelle de erc20_lean` (verbatim) |
| 12 | `# Exercice 2 : Monte-Carlo 1000 traces x 200 ops (200 000 transitions)` | exercice | stub compilable : `record McResultEtendu(long? Violations, long? PireSolde, long? PireEcart)` puis `McResultEtendu? resultatEtendu = null;` — les trois clés de la source, réécrites en propriétés C# ; **une seule** ligne, `Exercice a completer : Monte-Carlo etendu (1000 x 200)` (verbatim) |
| 14 | `# Exercice 3 : pinpoint des hypotheses et lemmes cles de transfer_preserves_supply` | exercice | stub compilable : `record PreuveReponse(string? HypotheseCle, string? LemmeIntermediaire, string? ArithmetiqueNat)` puis `PreuveReponse? resultatPreuve = null;` ; **une seule** ligne, `Exercice a completer : pinpoint de la preuve de transfer_preserves_supply` (verbatim) |

Les dix cellules markdown (0, 1, 3, 5, 6, 8, 9, 10, 13, 15) sont reprises telles quelles, **sauf la cellule 0 et la cellule 10**, dont les réécritures sont listées une par une dans « Objet ». La cellule 1 (invariant côté Solidity), la cellule 3 (lecture de la sortie), la cellule 5 (lecture des codes), la cellule 6 (la garantie formelle), la cellule 8 (lecture de la simulation), la cellule 9 (résumé), la cellule 13 (exercice 3) et la cellule 15 (références) sont **mot pour mot**.

## Sortie observée

Amorce exécutée le 01/01/2027 sur le siège ai-01 : `dotnet-script` 2.0.1, SDK .NET 10.0.116, runtime .NET 10.0.16, culture forcée à `InvariantCulture`. **Code de sortie 0, stderr vide.** Comparaison ligne à ligne avec les sorties commitées de la source (après normalisation `\r\n` → `\n`) : **62 lignes comparées, 62 lignes retrouvées, 0 écart**.

Cellule 2 :

```text
Trace jouet (5 ops) :
  [t0 init] Σ balances = 0, totalSupply = 0, invariant = True
  [t1 mint Alice 100] Σ balances = 100, totalSupply = 100, invariant = True
  [t2 mint Bob 50] Σ balances = 150, totalSupply = 150, invariant = True
  [t3 Alice -> Bob 30, supply INCHANGE] Σ balances = 150, totalSupply = 150, invariant = True
  [t4 burn Alice 20] Σ balances = 130, totalSupply = 130, invariant = True
```

Cellule 4 :

```text
========================================================================
TRANSFER  (offre totale INCHANGE)
========================================================================
Solidity (SC-7 SimpleERC20) :
  require(_balances[from] >= amount, 'ERC20: insufficient balance');
  _balances[from] -= amount;
  _balances[to]   += amount;       # +amount a to, -amount a from, supply !=

Lean (erc20_lean/ERC20/Ops.lean) :
  def transfer (s src dst amount) : State n :=
    { balances := fun a =>
        if a = src then s.balances a - amount
        else if a = dst then s.balances a + amount
        else s.balances a,
      totalSupply := s.totalSupply }    # <- INCHANGE, pivot de l'invariant

========================================================================
MINT  (offre et soldes en parallele)
========================================================================
Solidity (SC-7 SimpleERC20) :
  _totalSupply += amount;
  _balances[to] += amount;

Lean (erc20_lean/ERC20/Ops.lean) :
  def mint (s dst amount) : State n :=
    { balances := fun a => if a = dst then s.balances a + amount else s.balances a,
      totalSupply := s.totalSupply + amount }    # <- +amount ici ET la

========================================================================
BURN  (offre et soldes en parallele, garde solde >= amount)
========================================================================
Solidity (SC-7 SimpleERC20) :
  require(_balances[from] >= amount, 'ERC20: insufficient balance');
  _totalSupply -= amount;
  _balances[from] -= amount;

Lean (erc20_lean/ERC20/Ops.lean) :
  def burn (s src amount) : State n :=
    { balances := fun a => if a = src then s.balances a - amount else s.balances a,
      totalSupply := s.totalSupply - amount }    # <- -amount ici ET la
```

Cellule 7 :

```text
Monte-Carlo : 200 traces x 50 ops, seed=42

  n_trials = 200
  ops_per_trial = 50
  total_ops = 10000
  violations_invariant = 0
  pire_solde = 0
  pire_ecart_totalSupply = 0

Aucune violation observee sur 10 000 transitions.
C'est CONFORTANT, mais PAS une preuve : un cas non couvert par le RNG
peut exister (e.g. une trace dedoublee sur 2^1000 transitions).
La GARANTIE formelle du lac erc20_lean, elle, est mecanique et exhaustive.
```

Cellule 11 :

```text
Exercice a completer : contrat BrokenERC20 vs garantie formelle de erc20_lean
```

Cellule 12 :

```text
Exercice a completer : Monte-Carlo etendu (1000 x 200)
```

Cellule 14 :

```text
Exercice a completer : pinpoint de la preuve de transfer_preserves_supply
```

## Règles de portage

1. **Les nombres et les verdicts sont ceux du Python, pas la mise en page.** Un booléen, un tuple, un `record`, un dictionnaire s'affichent **comme .NET les écrit**, et **aucune classe utilitaire ne sert à imiter les formes Python**. Cette page n'imprime **aucune** collection : le seul booléen imprimé est l'invariant (`True`), que .NET rend `True` comme Python. **Aucune** classe `Formes` / `FormeBooleen` / `FormeMatrice…` n'est nécessaire ici — **zéro** aide de format, parce que **zéro** format n'est en jeu.
2. **Culture invariante.** La première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque formatage passe `CultureInfo.InvariantCulture` explicitement. Aucun nombre décimal n'est imprimé sur cette page, mais la règle s'applique si l'étudiant complète les exercices.
3. **Le silence.** Une cellule muette n'imprime **rien**. Ici, **toutes** les cellules de code impriment au moins une ligne ; aucune n'est muette. Les `// Exige : …` et les `// TODO etudiant` sont des **commentaires** : ils ne produisent aucune sortie.
4. **Les exercices sont des stubs compilables** : `// TODO etudiant`, sans solution ni indice ajouté, et ils rendent `null` — **jamais** `0`, **jamais** `""`, **jamais** une solution pré-remplie. Chaque cellule d'exercice imprime **une seule** ligne, **verbatim** : `Exercice a completer : contrat BrokenERC20 vs garantie formelle de erc20_lean` (cellule 11), `Exercice a completer : Monte-Carlo etendu (1000 x 200)` (cellule 12), `Exercice a completer : pinpoint de la preuve de transfer_preserves_supply` (cellule 14). L'orthographe est **celle de la source** : `Exercice a completer`, **sans accent**, et la ligne source **suffixée** de son libellé descriptif est conservée telle quelle (forme mesurée sur les jumeaux C# déjà livrés dans cette campagne, `ANALYSE-14` du lot n°41).
5. **Aucune construction Python ne subsiste dans un commentaire.** La cellule 11 réécrit `# Etape 2 : compile + deploy via forge_compile_and_deploy (cf. SC-7 cellule 10).` en `# Etape 2 : compiler et deployer le contrat (outil de la serie SC-7, cf. SC-7 cellule 10).` (`forge_compile_and_deploy` est une aide **Python** de SC-7) et réécrit l'indice `print(f"Σ balances = {deployer + receiver}, totalSupply = {broken.totalSupply()}")` en interpolation C# : `Console.WriteLine($"Σ balances = {deployer + receiver}, totalSupply = {broken.TotalSupply()}")`. Les cellules 12 et 14 réécrivent leurs dictionnaires `{"violations": …}` / `{"hypothese_cle": …}` en `record` C# (propriétés `Violations`, `PireSolde`, `PireEcart` ; `HypotheseCle`, `LemmeIntermediaire`, `ArithmetiqueNat`) — **aucun** littéral de dictionnaire Python ne subsiste. `None` devient `null`.
6. **Les consignes d'exercice sont réécrites en objets C#** (cellule 10) : voir « Objet ». Les noms `IERC20`, `require(…)`, `Invariant.lean`, `sum_univ_split`, `omega` sont des constructions **Solidity** ou **Lean** : ils restent **tels quels**, ils ne sont pas des API Python à porter.
7. **Les identifiants de la source** qui sont des identifiants C# valides sont conservés tels quels : `initial_state` → `InitialState`, `assert_invariant` → `AssertInvariant`, `mint` → `Mint`, `burn` → `Burn`, `transfer` → `Transfer`, `mc_traces` → `McTraces`, `result` → `resultatEtendu` / `resultatPreuve` (deux cellules, donc deux noms distincts — **jamais** le même nom déclaré deux fois dans le noyau `.net-csharp`, qui partage un espace de noms entre toutes les cellules). Les `using`, la culture invariante, les types et les fonctions nommées s'écrivent dans la **première cellule de code** (cellule 2), avant leur premier usage, sans produire de sortie propre.
8. **Structure** : mêmes cellules que la source, mêmes indices et mêmes types — **16 cellules : 10 markdown, 6 code** ; ni ajout ni retrait. Les types (`record`) sont déclarés **une fois**, en fin de carnet. Chaque cellule de code commence par `#nullable enable` si elle annote un type référence avec `?` (cellules 11, 12, 14) ; aucune sortie ne porte `CS8632`.
9. **Seconde route pour chaque valeur imprimée** (écrite en clair dans les cellules de démonstration, sous la forme `// Exige : …`) : *cellule 2* — la somme des soldes est calculée **deux fois** (boucle explicite dans `AssertInvariant`, `Enumerable.Sum` dans `SommeBalancesLinq`) et l'offre totale de l'état est comparée à une offre **reconstruite depuis les seules opérations** (`mint` +, `burn` −, `transfer` inchangée) ; *cellule 7* — la même offre reconstruite est comparée à l'offre de l'état **à chaque pas de chaque trace**, et le compteur de violations est vérifié nul après coup. **Mesuré** : deux mutations de l'amorce (un `mint` qui ne crédite plus l'offre ; un `transfer` qui touche l'offre) sont **arrêtées** par ces contrôles (code de sortie 1), donc ils ne sont pas vacants. Aucun de ces contrôles ne compare le jumeau à une sortie Python : tous comparent **deux routes du jumeau**, et aucun n'empêche l'apprenant de changer un paramètre — les cellules d'exercice n'ont **aucun** contrôle.
10. **Aucune constante recopiée d'une sortie Python** : `0`, `100`, `50`, `150`, `130`, `200`, `5`, `42`, `200`, `50`, `10 000` sont des **SORTIES** ou des **PARAMÈTRES CITÉS** par la source (`n_holders=5`, `supply=0`, `mint 100`, `mint 50`, `transfer 30`, `burn 20`, `n_trials=200`, `ops_per_trial=50`, `seed=42`). Les seules constantes du carnet sont celles citées par la source. Le carnet **ne compare** jamais une valeur affichée à une valeur en dur.
11. **Aléa — la graine n'atteint aucun nombre imprimé** (voir « Objet ») : la cellule 7 reste donc **comparable caractère par caractère**, et le jumeau n'a pas besoin d'un tirage déterministe « identique » à celui de Python. Le jumeau garde la graine `42` (celle de la source) ; `Random` de la BCL suffit.
12. **Figures** : la source ne trace **aucune figure** — la règle d'échelle en nombre, la règle des quatre limites et la règle `record PlotSvg` sont **sans objet**, et le jumeau n'ajoute aucune figure.
13. **Lecture de fichier / réseau / mesure du temps** : la source ne lit aucun fichier, n'appelle aucun service et ne mesure aucune durée — **aucune tolérance** de ce chef. Les trois exercices n'appellent aucun service non plus ; l'exercice 1 reste un **stub** (le déploiement sur anvil n'est pas porté : le jumeau C# n'a ni réseau ni chaîne de compilation).
14. **Bibliothèque standard .NET seule** : aucun `#r`, aucun `#load`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier, aucun moteur tierce. La racine d'import de la source (`random`) n'a aucun équivalent NuGet à qualifier : **accrétion from scratch**.
15. **Fins de ligne** : le noyau `.net-csharp` écrit ses sorties en `\r\n` sur ce poste Windows ; la comparaison avec les sorties commitées se fait après normalisation `\r\n` → `\n`, comme l'organe de parité. Le jumeau ne doit surtout pas convertir les sorties en `\n` à la main.
16. **La comparaison est EXÉCUTÉE et ses données sont NON VIDES** (62 lignes, 0 écart) ; le grain est clos sur une PR vérifiée, pas sur une tentative.

## Tolerances

**Aucune tolérance : toutes les cellules sont comparées caractère par caractère** (62 lignes, 0 écart).

Justification de la cellule 7, la seule qui tire au hasard : **le tirage n'atteint aucun nombre imprimé** (mesuré, neuf graines → les six mêmes valeurs), donc sa sortie est comparable caractère par caractère comme les autres. La graine affichée (`42`) est le paramètre passé à la fonction, pas une valeur tirée.

Aucune autre cellule n'affiche de collection, de dictionnaire, de `Fraction`, de tuple, de `repr`, de figure, de sortie d'environnement ni de valeur dépendante d'une horloge : **aucune mise en page à tolérer**.
