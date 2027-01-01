[SPEC-DRAFT] SERRE-11-corps-quadratiques-reciprocite-quadratique : portage C# (jumeau .net-csharp, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-CSharp.ipynb`

Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

## Objet

Jumeau C# du carnet `SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb` (lot C# n°52) : les **corps quadratiques imaginaires** — le caractère de Legendre et la loi de réciprocité quadratique, la décomposition `p = a² + b²` dans `Z[i]` (Fermat des deux carrés), la décomposition `p = a² + ab + b²` dans `Z[ω]` (Eisenstein des deux triangulaires), la densité de Chebotarev mesurée par le symbole de Kronecker, et la parité du nombre de classes (Stark-Heegner).

**Census de la source (mesuré sur le dump de 446 lignes et sur `origin/main` = `73ee3a6af40`) : 20 cellules — 13 markdown, 7 code (3, 6, 9, 12, 15, 16, 17).** Les 7 cellules de code portent toutes une sortie (aucune cellule muette) ; la source ne trace **aucune figure**, ne lit **aucun fichier**, n'appelle **aucun service**, ne mesure **aucun temps** et ne lit **aucune horloge** (mesuré, cellule par cellule).

**Racines importées, cellule par cellule (mesuré) :** deux racines de la bibliothèque standard, `math` et `random`, rien d'autre — ni `numpy`, ni `scipy`, ni `sympy` (le texte de la cellule 0 l'affirme lui-même).

| Cellule | Import de la source | Ce qui est importé |
|---|---|---|
| 3 | `import random` | `random` : `random.seed(42)`, `random.choice`, `random.randrange` |
| 6 | `from math import isqrt` | `math.isqrt` (racine carrée entière) |
| 9 | *(aucun)* | réutilise `isqrt` et `premiers` de la cellule 6 |
| 12 | *(aucun)* | réutilise `premiers` de la cellule 6 |
| 15 | `from math import isqrt` | `math.isqrt` (redéclaré par la cellule) |
| 16 | *(aucun)* | réutilise `isqrt` |
| 17 | `from math import isqrt, gcd` | `math.isqrt`, `math.gcd` |

Côté C# : **BCL seule** — `System.Globalization` (culture invariante) et `System.Collections.Generic` (`List<>`, `HashSet<>`), plus `System.Random` pour le tirage. Aucun `#r`, aucun paquet NuGet, aucun pont Python, aucun réseau, aucune lecture de fichier. Accrétion **from scratch** (les racines `math`/`random` n'ont aucun équivalent NuGet à qualifier).

**Difficulté propre de cette page :** l'arithmétique n'est pas le piège — ce sont cinq points de portage, tous mesurés :

1. **Le tirage aléatoire.** La source tire avec le MT19937 de CPython (`random.seed(42)`) ; .NET n'a pas ce générateur dans la BCL. Mais **le nombre imprimé ne dépend d'aucune valeur tirée** (mesuré, voir « Règles de portage ») : le tirage peut donc différer sans que la sortie bouge.
2. **Le modulo Python.** `D % 4` en Python donne `1` pour `D = -3` ; en C#, `-3 % 4 = -1`. Le test de discriminant (`assert D < 0 and D % 4 in (0, 1)`) casse si le modulo n'est pas corrigé — c'est le **premier échec observé** de l'amorce (mesuré : `System.Exception : Discriminant invalide : -3.`).
3. **Le format `:.4f`.** Les trois ratios de la cellule 12 (densités de Chebotarev) sont formatés à quatre décimales : `0.4987`, `0.4997`, `0.4988`.
4. **Les deux branches de liste mortes.** La cellule 6 (`echecs[:5]`) et la cellule 16 (`decompositions_multiples[:5]`) n'impriment une **liste Python** que si la liste est non vide — mesuré : les deux listes sont **vides**, la branche n'est jamais atteinte, et aucune liste n'est donc jamais imprimée.
5. **Les trois cellules d'exercice** (15, 16, 17) : la source y **calcule et affiche** un résultat mesuré (voir « Règles de portage », § Sort des exercices).

**Prose : reprise intégrale, à trois exceptions, listées une par une avec leur index.** Cette page ne contient **aucune** cellule « Versions » et **aucune** mention « Pas de jumeau C# » (mesuré sur les 13 cellules markdown) : rien à réécrire de ce côté.

| Index | Nature de l'exception |
|---|---|
| 0 | **Barre de navigation** : le lien entrant vers le jumeau C# est ajouté à la suite du lien vers le jumeau Rust, séparé par ` | ` — forme mesurée : `[<< SERRE-10-empilements-borne-lp-cohn-elkies-Python](SERRE-10-empilements-borne-lp-cohn-elkies-Python.ipynb) | [Index](README.md) | [SERRE-12-formes-quadratiques-binaires-nombre-classes-Python >>](SERRE-12-formes-quadratiques-binaires-nombre-classes-Python.ipynb) | [jumeau Rust](SERRE-11-corps-quadratiques-reciprocite-quadratique-Rust.ipynb)` → le jumeau C# s'ajoute à la suite, dans la même phrase, un seul lien. **Paragraphe « Outil »** : réécrit pour la BCL — « Python stdlib pur » → « bibliothèque standard .NET seule (BCL) », la phrase sur `numpy`/`scipy`/`sympy` → l'absence de `#r` et de paquet NuGet, et « le carnet n'importe que `math` et `random` » → « le carnet n'utilise que la BCL (`System.Globalization`, `System.Collections.Generic`) et `System.Random` ». Le reste du paragraphe (crible d'Eratosthène, `O(sqrt(p))`, `p ≤ 10^6`, `p ≤ 10^5`) est repris mot pour mot. |
| 18 | **Conclusion** : « s'arithmétiser en Python stdlib » → « s'arithmétiser en C#, bibliothèque standard .NET seule » ; « énumération des formes réduites de Gauss en Python stdlib » → « … en C# (BCL seule) ». Une phrase finale est ajoutée, sur le modèle du jumeau Rust de cette page (mesuré, cellule 18 de `SERRE-11-...-Rust.ipynb`) : « Ce jumeau C# rejoue le même fil pédagogique que le carnet Python de la série, avec les mêmes calculs et les mêmes vérifications. » |
| 19 | **Ressources** : la liste est reprise mot pour mot ; une ligne de pied de page est ajoutée, sur le modèle du jumeau Rust de cette page : `> Jumeau C# de [SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb](SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb).` |

Les dix autres cellules markdown (1, 2, 4, 5, 7, 8, 10, 11, 13, 14) sont reprises **mot pour mot** : aucune ne nomme d'API Python (`Fraction(…)`, `10**9`, `succ`, `p`/`q` comme objets Python, `==` sur des listes de listes — aucune occurrence, mesuré). La cellule 4 conserve la phrase « la cellule 16 (exercice 1) confirme … » : c'est un décalage d'indice **de la source** (l'exercice 1 est la cellule 15), reproduit tel quel — le jumeau garde les mêmes indices que la source, donc le même décalage ; le jumeau Rust de cette page l'a de même (mesuré).

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 3 | `# Noyau 1 : caractere de Legendre (voie Euler).` | calcul + aléa | `legendre(long d, long p)` par critère d'Euler (`mod_pow`, élévation binaire) ; tirage `new Random(42)` sur la liste des premiers de 5 à 999 (`est_premier`) ; compteur `ok` **total** ; une ligne `Legendre Euler : 200/200 paires bien definies` |
| 6 | `# Noyau 2 : decomposition p = a^2 + b^2 pour p premier, p = 1 mod 4.` | calcul (Cornacchia) + crible | `two_squares(long p)` → `(long, long)?` (`None` → `null`) ; `premiers(int n)` (crible) ; **trois** lignes : effectifs par classe de residues, `168/168`, puis `Aucun echec : …` |
| 9 | `# Noyau 3 : decomposition p = a^2 + ab + b^2 pour p premier, p = 1 mod 3.` | calcul (double boucle) | `two_triangles(long p)` → `(long, long)?` ; **deux** lignes (`81` / `87` puis `168/168`) |
| 12 | `# Noyau 4 : symbole de Kronecker et mesure de densite.` | calcul + format | `kronecker_neg1` / `kronecker_neg2` / `kronecker_neg3` ; ratios rendus par `ToString("0.0000", CultureInfo.InvariantCulture)` (forme `:.4f`) ; **quatre** lignes |
| 15 | `# Exercice 1 : la loi de reciprocite quadratique vue comme une identite de comptage.` | exercice (porté en code) | `premiers_jusque(int n)` (premiers de 3 à n) ; double boucle sur les 990 paires ; **une** ligne `Reciprocite verifiee : 990/990 sur les paires de premiers distincts <= 200` |
| 16 | `# Exercice 2 : pour p = 1 mod 4, la decomposition p = a^2 + b^2 est UNIQUE` | exercice (porté en code) | unicité par balayage de `a` ; **une** ligne `Unicite (a >= b > 0) : 80/80` ; branche `ATTENTION -- exceptions : …` morte (mesuré : liste vide) |
| 17 | `# Exercice 3 : predire la parite du nombre de classes de Q(sqrt(-d)) pour d sans facteur carre.` | exercice (porté en code) | `sans_facteur_carre`, `formes_reduites`, `facteurs_premiers` ; **quatre** lignes (607, la ligne OEIS, `25/121`, `121/121`) |

Les sept cellules de code gardent **les mêmes index, le même type et le même contenu fonctionnel** que la source : ni ajout ni retrait (20 cellules : 13 markdown, 7 code).

## Sortie observée

Amorce exécutée (`.net-csharp`, BCL seule, `dotnet-script`, SDK .NET 10) : **code de sortie 0, sortie d'erreur vide, 16 lignes**. Comparaison ligne à ligne avec les sorties commitées de la source (blocs `----- OUTPUT -----` du dump, 7 blocs, 16 lignes) : **16 lignes comparées, 0 écart**. Les blocs ci-dessous sont la sortie **verbatim** de l'amorce.

Cellule 3 :
```
Legendre Euler : 200/200 paires bien definies
```

Cellule 6 :
```
p <= 1000 : 80 premiers = 1 mod 4, 87 premiers = 3 mod 4, 1 pour p = 2
Verification du theoreme des deux carres : 168/168
Aucun echec : tous les premiers <= 1000 sont traites correctement
```

Cellule 9 :
```
p <= 1000 : 81 premiers = 1 mod 3 (3 inclus), 87 premiers = 2 mod 3
Verification du theoreme des deux triangulaires : 168/168
```

Cellule 12 :
```
Sur 9591 premiers p <= 100000 :
  ((-1/p)) = +1 : 4783 (0.4987) -- theorie 0.5000
  ((-2/p)) = +1 : 4793 (0.4997) -- theorie 0.5000
  ((-3/p)) = +1 : 4784 (0.4988) -- theorie 0.5000
```

Cellule 15 :
```
Reciprocite verifiee : 990/990 sur les paires de premiers distincts <= 200
```

Cellule 16 :
```
Unicite (a >= b > 0) : 80/80
```

Cellule 17 :
```
d sans facteur carre < 1000 : 607 (Stark-Heegner : seulement 9 donnent h = 1)
Voir : https://oeis.org/A014603 (Heegner numbers : -1, -2, -3, -7, -11, -19, -43, -67, -163)
Parite mesuree sur d < 200 : h impair pour 25/121 discriminants
Theorie du genre (h impair ssi |D| a un seul facteur premier) : 121/121 accords
```

## Règles de portage

1. **La règle du 31/12.** Les nombres et les verdicts sont ceux du Python, pas la mise en page. Un booléen, un tuple, un `record`, un dictionnaire s'affichent **comme .NET les écrit**, et **aucune classe utilitaire ne sert à imiter les formes Python**. Une fonction reste dans la **cellule dont le texte l'explique**. Sur cette page, aucun tuple n'est imprimé (les seules listes imprimées le seraient dans deux branches mortes, mesurées) : la règle ne trouve donc **aucun** endroit où l'appliquer — le jumeau n'imprime que des entiers, des chaînes et des ratios.
2. **Culture invariante.** La première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque formatage passe `CultureInfo.InvariantCulture` explicitement (`ToString("0.0000", CultureInfo.InvariantCulture)`) ; la cellule qui formate les ratios porte `using System.Globalization;`. Le rendu des trois ratios est **identique** à celui de Python : les valeurs exactes sont `0.4986966948180586`, `0.4997393389636117` et `0.4988009592326139` (mesuré) — aucune n'est à un milieu d'arrondi, donc l'arrondi de .NET et celui de Python (au plus proche, demi-pair) coïncident.
3. **Silence.** Une cellule muette n'imprime **rien** ; les sept cellules de code de la source impriment toutes au moins une ligne, et le jumeau en imprime **exactement** le même nombre (16 lignes au total).
4. **Sort des exercices (cellules 15, 16, 17) — mesuré, et c'est le point le plus discutable de ce portage.** La règle de la maison (« un exercice devient un stub compilable qui rend `null` et **une seule** ligne `Exercice a completer` ») suppose une source dont les cellules d'exercice sont **déjà** des gabarits : c'est le cas de `SERRE-12` (mesuré : ses cellules d'exercice impriment `Exercice 1 a completer : is_fundamental(D)`). **Cette page n'est pas dans ce cas** : le dump de la source (446 lignes) ne contient **aucune** occurrence de la chaîne `Exercice a completer` (**0 occurrence mesurée**), et les trois cellules d'exercice **calculent et affichent** un résultat mesuré — `Reciprocite verifiee : 990/990 …` (cellule 15), `Unicite (a >= b > 0) : 80/80` (cellule 16) et quatre lignes sur la parité du nombre de classes (cellule 17). Le jumeau **suit la source** : les trois exercices sont portés **en code**, et leurs trois sorties sont comparées caractère par caractère, sans tolérance. C'est aussi ce que font les deux jumeaux déjà mesurés de cette même page et de sa voisine : le jumeau **Rust** de `SERRE-11` (cellules 15, 16, 17 en code, sorties identiques) et le jumeau **C#** de `SERRE-13` (cellules « Exo 1/2/3 » en code, sorties identiques).
   *Variante si la consigne du lot devait primer* (cellules 15, 16, 17 en stubs) : chacune rend `null` et imprime `Exercice a completer` ; il faut alors (a) une ligne de `## Tolerances` par cellule 15, 16 et 17 (« sortie d'exercice : la source calcule et affiche, le jumeau est un stub »), (b) réécrire la **cellule markdown 4** (elle affirme que « la cellule 16 (exercice 1) confirme » la réciprocité) et la **cellule markdown 14** (« Chaque exercice est une **cellule code exécutée** qui énonce sa mesure, **la calcule et l'affiche** »), ce qui sort de la liste des exceptions de prose autorisées, et (c) accepter que le jumeau C# diverge alors du jumeau Rust de cette page sur trois cellules.
5. **Le tirage de la cellule 3 — mesure, et comparabilité caractère par caractère.** Le nombre imprimé est `ok`, le compteur des paires pour lesquelles le caractère appartient à `{-1, 0, 1}` — ce qui est **toujours** vrai, `legendre` ne rendant que ces trois valeurs. Le nombre imprimé ne dépend donc d'**aucune** valeur tirée. Mesure : la cellule 3 de la source, rejouée avec les graines **42, 0, 1, 7, 12345 et 999983**, imprime **la même ligne** dans les six cas (`Legendre Euler : 200/200 paires bien definies`) ; l'amorce C# rejoue la même boucle avec les graines 0, 1, 7 et 12345 et exige le même total (`// Exige : …`). Le générateur de .NET (`System.Random`, graine 42) ne produit donc **pas** les mêmes tirages que le MT19937 de CPython — sans conséquence sur la sortie, qui est **comparée caractère par caractère**. Le twin Rust de cette page, lui, utilise un portage local du MT19937 de CPython (`myia_nb::pyrandom::PyRandom`) pour reproduire les tirages exacts : c'est une **différence d'idiome connue**, à consigner dans la fiche de paire, sans effet sur les valeurs.
6. **Modulo Python.** Le `%` de Python a toujours le signe du diviseur ; le `%` de C# a le signe du dividende. La source teste `D % 4 in (0, 1)` sur un discriminant **négatif** : le jumeau utilise un helper `mod(long a, long b)` (signe du diviseur) pour ce test. Sans cette correction, l'amorce s'arrête sur `Discriminant invalide : -3.` (mesuré).
7. **Racine carrée entière.** `int(p ** 0.5)` (flottant puis troncature) devient `isqrt(long n)` (entier exact) ; pour les nombres premiers `p ≤ 1000` les deux valeurs coïncident (mesuré : aucun premier n'est un carré parfait, et le flottant n'introduit pas d'écart dans cette plage). La borne de la cellule 9 devient `isqrt(p) + 2`.
8. **`None` → `null`.** `two_squares` et `two_triangles` rendent `(long, long)?` ; les tuples ne sont jamais imprimés.
9. **Noms.** Tous les identifiants de la source sont des identifiants C# valides et sont conservés tels quels (snake_case, comme dans les jumeaux C# de la série `Serre100` déjà livrés) : `legendre`, `two_squares`, `two_triangles`, `premiers`, `premiers_jusque`, `kronecker_neg1`, `kronecker_neg2`, `kronecker_neg3`, `sans_facteur_carre`, `formes_reduites`, `facteurs_premiers`. Les aides **nouvelles** (seconde route) portent un nom distinct : `isqrt`, `mod`, `mod_pow`, `pgcd`, `est_premier`, `est_carre_residuel`, `compter_paires`, `compte_deux_carres`, `compte_deux_triangles`, `compte_formes_par_ac`, `forme_ratio`.
10. **Une seule déclaration par nom de haut niveau.** Le noyau `.net-csharp` partage un seul espace de noms entre toutes les cellules : la source **redéclare** `legendre` dans la cellule 15 et réimporte `isqrt` — le jumeau déclare `legendre` **une seule fois** (cellule 3) et `isqrt` **une seule fois**. Chaque cellule porte ses instructions dans un bloc `{ … }` pour que les variables locales (`ok`, `total`, `ds`, …) ne se collisionnent pas d'une cellule à l'autre.
11. **Fonctions dans la cellule qui les explique.** `legendre` et `isqrt` (cellule 3), `two_squares` et `premiers` (cellule 6), `two_triangles` (cellule 9), `kronecker_neg1/2/3` (cellule 12), `premiers_jusque` (cellule 15), `sans_facteur_carre`, `formes_reduites`, `facteurs_premiers` (cellule 17) — mêmes emplacements que la source.
12. **Aucune constante recopiée d'une sortie Python.** Toutes les valeurs affichées sont **calculées** par la cellule du jumeau ; les seules constantes sont celles citées par la source (`200`, `1000`, `100000`, `5`, `999`, `200`, `3`, `0.5000`, les bornes `a_max`, `bound`, `L = 200`, `|D|`, les seuils `p % 4`, `p % 3`, `p % 8`).
13. **Boucle `sans_facteur_carre` :** portée à l'identique, y compris son `f += 2` présent **seulement** dans la branche `else` (mesuré : la boucle termine ; le portage ne corrige pas la source).

## Tolerances

| Cellule | Grandeur comparée | Raison |
|---|---|---|
| 6 | mise en page de la liste `echecs[:5]` (branche **morte**, mesurée vide) | la source n'imprime jamais de liste Python sur cette page ; si la liste devenait non vide, le jumeau la rendrait **à la .NET** (valeurs identiques, rendu .NET) |
| 16 | mise en page de la liste `decompositions_multiples[:5]` (branche **morte**, mesurée vide) | idem : `Unicite (a >= b > 0) : 80/80` est imprimé tel quel ; la liste d'exceptions n'est jamais atteinte |

**Toutes les autres sorties sont comparées caractère par caractère** : les 16 lignes des cellules 3, 6, 9, 12, 15, 16 et 17 (les deux lignes de cellule 6 et de cellule 16 ci-dessus étant, elles aussi, identiques sur la sortie réellement produite) ont été **retrouvées à l'identique** — 16 lignes commitées, 16 lignes retrouvées, **écart vide**. Aucune tolérance n'est nécessaire pour les valeurs, pour les formats (`:.4f`, `0.0000`), pour l'aléa de la cellule 3 (mesuré sur six graines) ni pour quoi que ce soit d'autre.

---

*Amorce du spécifieur : `D:\vllm\.tmp\cslot52\SERRE-11-corps-quadratiques-reciprocite-quadratique_amorce.csx`, sortie capturée dans `SERRE-11-corps-quadratiques-reciprocite-quadratique_amorce.out` — exécution `C:\Users\MYIA\.dotnet\tools\dotnet-script.exe`, **exit 0, sortie d'erreur vide (0 octet)**, 16 lignes de sortie. La comparaison ligne à ligne a été faite par `compare_outputs.py` (normalisation `\r\n` → `\n`) : 16 lignes comparées, 0 écart. Les assertions `// Exige : …` (seconde route) sont présentes dans les cellules 3, 6, 9, 12, 15 et 17.*

*Secondes routes utilisées (chacune compare deux routes du jumeau, jamais une sortie Python) : cellule 3 — le signe de `legendre` est recalculé par **énumération des carrés non nuls** modulo `p`, et le compteur est rejoué avec quatre autres graines ; cellule 6 — la **unicité** de `p = a² + b²` est recomptée par une seconde énumération (`b` parcouru, `a` déduit de `p - b²`), et les trois effectifs sont recomptés par un **histogramme des classes de résidus** ; cellule 9 — unicité recalculée par la même technique sur `a² + ab + b²`, effectifs recalculés par histogramme modulo 3 ; cellule 12 — les trois effectifs de Kronecker sont recalculés par des **histogrammes de classes de résidus** (modulo 4, 8 et 3) et le total des premiers impairs est recompté ; cellule 15 — les deux symboles sont recalculés par énumération des carrés, et leur produit est comparé au signe théorique ; cellule 17 — le nombre de classes `h(D)` est recalculé par une **énumération par les couples `(a, c)`** (`b² = 4ac - |D|`), au lieu du parcours `(a, b)` de la source ; les deux routes coïncident sur les 121 discriminants mesurés.*

*Suite attendue du portage (hors périmètre de l'amorce) : liens entrants (barre de navigation de la cellule 0, ligne de pied de page de la cellule 19), ligne `README.md` du dossier `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/` (ligne 21, forme mesurée : ` · [jumeau C#](SERRE-11-corps-quadratiques-reciprocite-quadratique-CSharp.ipynb)` ajouté à la suite du lien du jumeau Rust, une seule ligne ajoutée, rien déplacé), fiche de paire `scripts/notebook_tools/twin_pairs.d/serre-11-corps-quadratiques-reciprocite-quadratique-c.yaml` (à créer : `parity_level: semantic`, `implementation_independence: independent-rewrite`, `engines` par côté — Python « bibliothèque standard Python seule (`math`, `random`) », C# « bibliothèque standard .NET seule (`System.Globalization`, `System.Collections.Generic`, `System.Random`) », Rust « bibliothèque standard seule » — et `known_differences` nommant le générateur aléatoire : MT19937 conforme à CPython côté Rust et `System.Random` côté C#, **sans effet sur les valeurs imprimées**, mesuré), puis attestation `check_twin_parity.py --update --pair "SERRE-11-corps-quadratiques-reciprocite-quadratique" --by myia-ai-01:vllm`.*

*Source : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb` (sur `origin/main` = `73ee3a6af40`, blob `86b4ea833bd6`) ; jumeau Rust déjà livré : `SERRE-11-corps-quadratiques-reciprocite-quadratique-Rust.ipynb` (blob `2241b8c2b13b`, introduit par le commit `6850d843c36`) — hors périmètre, aucune de ses cellules n'est modifiée.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
