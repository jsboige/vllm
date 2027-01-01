Lot « C# · vllm n°41 » — **quatre** jumeaux C# (noyau `.net-csharp`, **bibliothèque standard .NET seule**) : des carnets Python qui ont un jumeau Rust sur `origin/main` et **aucun** jumeau C#.

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8270220362 — ANALYSE-14-Euler-Navier-Stokes — Euler pour Navier-Stokes : le flot qui ne s'arrête pas

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-Python.ipynb`

- spec en commentaire 8270106071 — QC-Py-Cloud-09-OptionWheel — la roue d'options : la surface et le prix

  Cible : `MyIA.AI.Notebooks/QuantConnect/Python/QC-Py-Cloud-09-OptionWheel-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/QuantConnect/Python/QC-Py-Cloud-09-OptionWheel-Python.ipynb`

- spec en commentaire 8270110127 — Video-02-6-Video-Architecture-Licensing — architecture vidéo et licences des modèles

  Cible : `MyIA.AI.Notebooks/GenAI/Video/02-Advanced/Video-02-6-Video-Architecture-Licensing-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/Video/02-Advanced/Video-02-6-Video-Architecture-Licensing-Python.ipynb`

- spec en commentaire 8270386780 — Complexity-03p-TroisCorps-PSPACE-ReductionTQBF — trois corps, PSPACE, réduction TQBF

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb`

**Une cible retirée après vérification** : `LANGLANDS-09-bsd-complete-varietes-abeliennes` était partie du lot, mais la page est **déjà revendiquée** par la lane `myia-po-2025:roo-extensions` dans son lot ouvert `jsboige/CoursIA#35932` (spec `[SPEC-DRAFT]` du 30/12 12:35:47Z et du 31/12 11:39:35Z, `[CLAIMED]` du 31/12 13:25:16Z). La spec correspondante a été retirée de cette issue — le détail est en commentaire `[NOTE]` (8270289831) et dans le dépôt de la lane (`myia_vllm/_iteration_log/nb_coder_lots/lot41/`). **Méthode** : la recherche de revendication qui tranche se fait sur le **nom exact du fichier cible** (`…-CSharp.ipynb`) dans les **corps et commentaires** des lots ouverts ; une recherche sur le seul nom de base (dans les titres) ne voit pas une spec qui cite le nom de fichier.

**Choix, mesuré le 01/01 sur `origin/main` (clone en lecture seule `D:/Production/nbcoder/coursia-tapis`, HEAD `16f908959`)**

- Départ : les pages qui portent un jumeau `-Rust.ipynb` et **aucun** jumeau `-CSharp.ipynb` sous le même nom de base — **61 pages** au relevé (3 327 carnets scannés : 1 665 `-Python`, 544 `-Rust`, 844 C#) ; le tri est refait sur le HEAD courant, pas sur un census précédent.
- Quatre prises : `ANALYSE-14` (19 cellules, 4 de code, aucune importation, trois cellules d'exercice), `QC-Py-Cloud-09` (22 cellules, 6 de code, `math`), `Video-02-6` (19 cellules, 5 de code, aucune importation, page textuelle), `Complexity-03p` (35 cellules, 9 de code, `fractions` et `math`). Chacune a son jumeau Rust sur `origin/main` et aucun jumeau C# (mesuré) ; aucune ne trace de figure, ne tire au hasard, ne lit de fichier, n'appelle le réseau, ne mesure le temps (mesuré, cellule par cellule).
- **Recherche de revendication** : les quatre noms de fichier cibles sont **libres** — aucune spec `[SPEC-DRAFT]`, aucun `[CLAIMED]` d'un autre lot ne les cite (relevée le 01/01 sur les **corps et commentaires** des lots C# ouverts `#35932`, `#35933`, `#35797` et sur l'ensemble du dépôt) ; les seules occurrences historiques sont des specs Rust **closes** (#34146 `QC-Py-Cloud-09`, #34664 `Video-02-6`, #34085 `Complexity-03p`, #34609 `ANALYSE-14`).
- **Fiches de paire** : `analyse-14-euler-navier-stokes.yaml` existe dans `scripts/notebook_tools/twin_pairs.d/` (niveau `semantic`, réécriture indépendante, jumeau Rust cité, « aucun jumeau C# » noted) ; aucune fiche n'existe encore pour `QC-Py-Cloud-09`, `Video-02-6` et `Complexity-03p` — elles sont créées par le portage, sur le modèle des fiches voisines.

**Ce que portent les quatre specs**

- Amorce du spécifieur **exécutée avant l'envoi au codeur** sur le siège ai-01 (SDK .NET 10.0.116, `dotnet-interactive` 1.0.712001, runtime .NET 10.0.16, culture forcée à invariante) : les sorties annoncées sont **observées**, pas recopiées.
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucun Lean, aucune lecture de fichier, aucun tirage, aucune figure.
- Les formes imprimées sont celles de la source : booléens `True`/`False`, listes et tuples avec leurs simples quotes, `repr` des dictionnaires, flottants avec leur zéro décimal, séparateurs de milliers — chacune par une **fonction nommée** du carnet, jamais par l'interpolation d'un type composite.

**Règles que les quatre specs répètent** : culture invariante explicite à chaque formatage ; un stub d'exercice compile, s'exécute, porte `// TODO etudiant` et rend `null` (jamais `0`) ; **aucune constante recopiée** d'une sortie Python (chaque valeur affichée est recalculée, et une seconde route est écrite en clair dans les cellules de démonstration) ; les liens entrants reprennent la forme du lien `[jumeau Rust]` de la même barre ; la parité vit **hors** du carnet (attestation de paire), jamais en assertions contre la sortie Python.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. `[DELIVERED]` à l'atterrissage de la PR.

**Cadence de la campagne** : la lane a relancé ce lot le 01/01 sur demande du user, **hôte à la limite ROUGE/ORANGE** (15,1 Go disponibles) — la file est alimentée **deux grains à la fois**, un départ par 300 s, et les deux grains restants ne partent que si les disponibles remontent ; arrêt immédiat sous 13 Go disponibles.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
