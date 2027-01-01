[Origami C#] Lot « C# · vllm n°52 » — cinq jumeaux C# (noyau `.net-csharp`)

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire — GameTheory-04l — complexité du calcul d'un équilibre de Nash : PPAD, END-OF-LINE et la factorisation (équilibre mixte 2×2 en fractions exactes, vérificateur d'équilibre, croissance du nombre de paires de supports, graphe END-OF-LINE et rejet d'un graphe illégal)

  Cible : `MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-Python.ipynb`

- spec en commentaire — SERRE-11 — corps quadratiques et réciprocité quadratique (caractère de Legendre par le critère d'Euler, décomposition en somme de deux carrés, symbole de Kronecker et densité)

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb`

- spec en commentaire — App-25b — base de motifs Rush Hour (recherche exhaustive des motifs, tablier, orientation, véhicules)

  Cible : `MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-Python.ipynb`

- spec en commentaire — SC-07b — vérification d'invariants ERC-20 (structure du contrat, conservation de `totalSupply`, solde nul, violations)

  Cible : `MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-Python.ipynb`

- spec en commentaire — Audio-06-3 — comparaison A/B des modèles de diffusion audio (données relevées à la main, tableaux comparatifs)

  Cible : `MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/Audio-06-3-Diffusion-Comparison-A-vs-B-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/Audio-06-3-Diffusion-Comparison-A-vs-B-Python.ipynb`

**Ce que portent les cinq specs**

- **La règle du 31/12, d'abord** : les nombres et les verdicts sont ceux du Python, **la mise en page est celle de C#**. Un booléen, un tuple, un `record`, un dictionnaire s'affichent comme .NET les écrit, et **aucune classe utilitaire ne sert à imiter les formes Python** ; une fonction reste dans la cellule dont le texte l'explique. Les seules aides admises sont des **formats de nombre** (alignement, décimales, pourcentage), pas des réimpressions de structure.
- **BCL seule** pour les cinq pages : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier. Le type rationnel exact (`Fraction`) est écrit dans le carnet quand la page en a besoin.
- **Chaque spec porte sa sortie observée**, verbatim, issue d'une **amorce** rejouée localement par `dotnet-script` (SDK .NET 10.0.116, runtime 10.0.16) : 0 erreur, sortie d'erreur vide. La comparaison ligne à ligne contre les sorties commitées de la source est **publiée dans la spec**, écart par écart.
- **Tolérances déclarées, une par cellule** : une page qui **mesure le temps** (App-25b : durées de construction, de recherche et d'isolement) ou qui rend une **collection Python** (GameTheory-04l : listes des sources, des puits et des gains du support) porte une ligne de tolérance qui dit **ce qui est comparé** et **pourquoi** ; le reste est comparé caractère par caractère.
- **Aléa** : la seule page qui tire au hasard (SC-07b, `Random(42)`) a été **mesurée** — sur neuf graines, les six valeurs imprimées ne changent pas : le tirage n'atteint aucun nombre imprimé, la cellule reste comparable.
- **D'où viennent les cibles** : census sur `origin/main` = `73ee3a6af409` du clone en lecture seule `D:/Production/nbcoder/coursia-tapis` ; **969 pages Python sans jumeau C#** après filtrage des titres de PR ouvertes ; **neuf** d'entre elles sont en bibliothèque standard seule, sans figure et sans exercice de code — les cinq retenues y sont.
- **Pas de figure** : aucune des cinq sources ne trace de figure (mesuré cellule par cellule).
- **Cellules markdown** : reprises mot pour mot, sauf la barre de navigation (lien entrant vers le jumeau C#), les énoncés d'exercice qui nomment des API Python (réécrits en objets C#), et la mention « Pas de jumeau C# » quand elle existe.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
