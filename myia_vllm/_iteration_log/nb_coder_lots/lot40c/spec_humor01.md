[SPEC-DRAFT] Humor-01-humor-intro : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-CSharp.ipynb`

Spec portage C# -- Humor-01 — Détection d'humour : le problème, binaire contre typologie mécanique (lot C# · vllm n°40)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36118

## Objet

Jumeau C# du carnet Humor-01-humor-intro : la détection d'humour binaire (« est-ce de l'humour ? ») contre la typologie mécanique (« par quel mécanisme ? » : pun / sociale / topical), sur dix exemples construits pour le cours. Sept cellules de code : les dix exemples et leur affichage tronqué, l'accord entre un étiquetage personnel et la référence, la répartition par forme, la baseline lexicale (dix verdicts, six exacts), trois cellules d'exercice. La source n'importe que `collections.Counter` (stdlib) ; ni figure, ni tirage, ni lecture de fichier, ni réseau. Le jumeau refait le même parcours avec la seule bibliothèque standard .NET : aucun NuGet, aucun pont Python.NET, aucun `#r`. Seule accrétion : le **comptage par forme**, qui remplace `Counter` par un comptage manuel conservant l'ordre d'apparition.

Prose reprise intégrale, à deux exceptions : le carnet ne nomme plus une API Python dans un commentaire ni dans une consigne (il nomme l'objet C# ou le concept), et les formes imprimées sont celles de la source (`True`/`False`, le `repr` des tuples et des dictionnaires, `None` rendu par `null` dans un stub). Au plus UNE phrase de conclusion sur sa fidélité au jumeau.

- Source Python : `MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-Python.ipynb` (20 cellules, 7 code — mesuré sur `origin/main` = `0d502c30deae7abcf1201c031fbb1e7563c63653`, blob `67710c18c6a49216cd9046f06097e18c98d35ca3`, inchangé)
- Cible C# : `MyIA.AI.Notebooks/GenAI/HumorDetection/Humor-01-humor-intro-CSharp.ipynb` (à créer)
- Jumeau Rust déjà livré : `Humor-01-humor-intro-Rust.ipynb` (sur `origin/main`) — troisième côté de la même page
- Noyau canonique : `.net-csharp` ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 2 | `# Dix exemples courts, construits pour le cours (pas des extraits de corpus).` | données + affichage | `Exemple[] exemples` (dix fiches, textes VERBATIM), comptage des humoristiques, la ligne récapitulative puis dix lignes `cle: [forme] texte[:72]` |
| 5 | `# Exercice 1 complété : votre étiquetage, puis l'accord avec la référence.` | annotateur + accord | `Etiquette[] mon_etiquetage` (dix couples), `accord_binaire` et `accord_typologique` CALCULÉS, les deux lignes `Accord …` puis la branche `Désaccord` (jamais déclenchée) |
| 8 | `resultat = None  # TODO étudiant` | exercice | stub `object? resultat = null;` + `Console.WriteLine("Exercice a completer")` |
| 9 | `# Répartition de référence : la typologie voit ce que le binaire ne voit pas.` | comptage | comptage manuel en BCL conservant l'ordre d'apparition des formes, `dict(par_forme)` rendu sous la forme Python `{'pun': 2, 'sociale': 3, 'topical': 2}` |
| 12 | `# Baseline lexicale maison : humoristique si la question ou l'exclamation est présente.` | calcul | `DECLENCHEURS` + `baseline_lexicale(string texte)` (nom et arité 1 conservés), dix verdicts `OK` ou `ÉCHEC` puis `Exactitude de la baseline lexicale : 6/10` |
| 15 | `# Exercice 2 à compléter : table croisée forme × binaire + parts par forme.` | exercice | stub `Dictionary<string, Dictionary<string, int>>? table_croisee = null;` + `Console.WriteLine(table_croisee is null ? "Exercice a completer" : "voir la suite")` |
| 17 | `# Exercice 3 à compléter : la règle de décision du pilote.` | exercice | stub `string? pilote = null;` + `Console.WriteLine(pilote is null ? "Exercice a completer" : pilote)` |

Les treize autres cellules (0, 1, 3, 4, 6, 7, 10, 11, 13, 14, 16, 18, 19) sont markdown : reprises telles quelles, SAUF deux mentions d'API Python (voir « Noms »).

## Amorce du spécifieur

Écrite et exécutée sous `.net-csharp` par le spécifieur, **avant** que la page parte au codeur ; une page sans amorce exécutée ne part pas au codeur (spec de portage, ligne 6 bis). Exécutée le 31/12/2026 sur le siège ai-01 : `D:\vllm\.tmp\cyc2347\lot40\amorce_humor01.ipynb` (cinq cellules `.net-csharp`, pilotées par `h01_amorce2.py` via `jupyter_client` ; dotnet-interactive 1.0.712001, SDK .NET 10.0.116, runtime .NET 10.0.16, culture invariante).

- `#r` de tête, épinglés : sans objet — BCL seule. Types centraux : deux `record` suffisent — `Exemple(string Cle, string Texte, bool EstHumour, string? Forme)` et `Etiquette(string Cle, bool EstHumour, string? Forme)` — plus des fonctions nommées de rendu des formes Python (`Booleen`, `Chaine`, `Forme`, `Couple`, `Compteur`). La source n'a aucun type nommé : ses dictionnaires deviennent des fiches typées ; le `record` est justifié (mesuré) parce que la page compare des couples champ à champ.
- Sortie observée, comparée caractère par caractère aux sorties committées de la source (après normalisation CRLF → LF, voir la note finale) :
  ```
  10 exemples : 7 humoristiques, 3 témoins non humoristiques
  H1: [pun] Quel est le comble pour un électricien ? De ne pas être au courant.
  H2: [pun] Les mathématiciens ne meurent pas vraiment : ils perdent leurs fonctions
  H3: [sociale] Que dit un escargot quand il croise une limace ? — T'as oublié ta coquil
  H4: [sociale] Pourquoi les plongeurs plongent-ils toujours en arrière ? Parce que sino
  H5: [sociale] Un homme entre dans un café. Ploum.
  H6: [topical] En 2026, le seul fichier qui se remplit tout seul, c'est le journal de l
  H7: [topical] Un modèle de langage entre dans un bar et commande un prompt. Le barman 
  T1: [témoin] La réunion de suivi est reportée à jeudi 14 h, salle 3B.
  T2: [témoin] L'eau bout à 100 degrés Celsius au niveau de la mer.
  T3: [témoin] Le formulaire C-43 doit être rempli en deux exemplaires.
  ```
  (cellule 2 : **identique au caractère près** aux onze lignes committées, tronquages et `—` de H3 compris.)
  ```
  Accord binaire      : 10/10
  Accord typologique  : 10/10
  ```
  (cellule 5 : identiques, espaces compris — six espaces après `binaire`, deux après `typologique` ; la branche `Désaccord` ne produit rien.)
  ```
  Humoristiques par forme : {'pun': 2, 'sociale': 3, 'topical': 2}
  Témoins non humoristiques : 3
  Le binaire dit seulement : 7 contre 3
  ```
  (cellule 9 : rendu de dictionnaire conforme à Python — apostrophes simples, `, ` entre les paires, `:` après la clé, ordre d'apparition : le comptage manuel conserve la forme ET l'ordre.)
  ```
  H1: prédit=humour / réel=humour -> OK
  H2: prédit=sérieux / réel=humour -> ÉCHEC
  H3: prédit=humour / réel=humour -> OK
  H4: prédit=humour / réel=humour -> OK
  H5: prédit=sérieux / réel=humour -> ÉCHEC
  H6: prédit=sérieux / réel=humour -> ÉCHEC
  H7: prédit=sérieux / réel=humour -> ÉCHEC
  T1: prédit=sérieux / réel=témoin -> OK
  T2: prédit=sérieux / réel=témoin -> OK
  T3: prédit=sérieux / réel=témoin -> OK
  Exactitude de la baseline lexicale : 6/10
  ```
  (cellule 12 : bloc identique au caractère près, `ÉCHEC` accentué compris.)
  ```
  Exercice a completer
  Exercice a completer
  Exercice a completer
  ```
  (cellules 8, 15, 17 : trois lignes identiques ; `voir la suite` n'est PAS imprimé — la branche `table_croisee is null` est bien prise. Forme VERBATIM, sans accent.)
  ```
  H1 -> (True, 'pun')
  H2 -> (True, 'pun')
  H3 -> (True, 'sociale')
  H4 -> (True, 'sociale')
  H5 -> (True, 'sociale')
  H6 -> (True, 'topical')
  H7 -> (True, 'topical')
  T1 -> (False, None)
  T2 -> (False, None)
  T3 -> (False, None)
  compteur -> {'pun': 2, 'sociale': 3, 'topical': 2}
  ```
  (cellule dédiée de l'amorce : ces onze lignes sont IDENTIQUES au `repr()` de Python pour les mêmes couples et le même dictionnaire — comparé chaîne à chaîne avec un `repr()` calculé par l'interpréteur Python.)
- Zéro erreur de noyau, zéro avertissement. Un premier essai donnait trois `CS8632` : `#nullable enable` dans la première cellule ne porte pas sur les suivantes du noyau interactif. Règle : **toute cellule qui annote un type référence avec `?` commence par `#nullable enable`** (cellules 2, 8, 15, 17).
- Chiffres à ne PAS recopier d'une sortie : `7`, `3`, `2`, `10/10`, `6/10` sont des SORTIES. Données du carnet : les dix textes, les dix étiquettes de la cellule 5, les deux déclencheurs `?` et `!`.
- Fins de ligne (mesuré) : le noyau `.net-csharp` écrit ses sorties en **CRLF** sur ce poste Windows ; la comparaison avec les sorties committées se fait après normalisation CRLF → LF, comme l'organe de parité. Le jumeau de la PR CoursIA#36104 porte lui aussi CRLF : c'est la convention des jumeaux C#, pas une divergence.
- Documentation d'API : `CultureInfo.InvariantCulture` (learn.microsoft.com) ; jumeaux de référence : Compression-11 (PR #36104) et Automata-04 (`origin/main`).

## Acceptation

- Mêmes entrées, mêmes valeurs. **Exige :** chaque valeur affichée est RECALCULÉE par le jumeau — aucune constante recopiée d'une sortie Python ; les seules données du carnet sont les dix textes, les dix étiquettes et les deux déclencheurs `?` et `!`. Aucun échafaudage de parité dans le carnet (CoursIA#31679) : ni assertion contre une sortie du jumeau, ni renvoi à un numéro de cellule de la source, ni `throw` bloquant un paramètre que l'étudiant veut changer. La parité vit HORS du carnet (attestation `twin_pairs.d/`, garde `twin-parity-changed`).
- ALÉA (mesuré) : aucun générateur aléatoire dans la source, aucun tirage dans le jumeau. Figures (mesuré) : la source n'en trace aucune (aucune sortie `image/*`, aucun `plt.`) ; le jumeau non plus. La règle `record PlotSvg` ne s'applique pas.
- Fratrie (mesuré) : premier C# de `HumorDetection/` (ni ce dossier ni `FallacyDetection/` n'en ont). Conventions : Compression-11 (lot n°39, PR CoursIA#36104) et Automata-04.
- Données : les dix textes sont DONNÉES CONSTRUCTITES pour le cours (« pas des extraits de corpus ») — repris VERBATIM, jamais reformulés ; les dix étiquettes de la cellule 5 aussi. Ne jamais les présenter comme recalculées.
- Exercices (mesuré) : trois stubs compilables, `// TODO étudiant`, sans solution ni indice ajouté ; consignes et indices conservés. La cellule 8 rend `null` (source : `None`), la 15 un `Dictionary<string, Dictionary<string, int>>?`, la 17 un `string?`. `baseline_lexicale` (cellule 12) n'est PAS un stub : complète, nom public et arité 1 conservés.
- Formes imprimées : une valeur affichée garde la FORME de la source. Mesuré : `True` / `False` (et non `true` / `false`), le couple `(True, 'pun')` / `(False, None)` (apostrophes simples, `None` en toutes lettres), le dictionnaire `{'pun': 2, 'sociale': 3, 'topical': 2}`, `Exercice a completer` VERBATIM (sans accent ; le jumeau Compression-11 affiche `Exercice à compléter`, accentué — divergence de CETTE page, non reproduite), `Accord binaire      : 10/10` (six espaces) et `Accord typologique  : 10/10` (deux), `H1: prédit=humour / réel=humour -> OK` (`ÉCHEC` accentué), `Exactitude de la baseline lexicale : 6/10`. Le `ToString` implicite d'un type composite n'est JAMAIS une sortie : les formes `repr` sont rendues par des fonctions nommées.
- Compteur : l'ordre des clés de `dict(par_forme)` est celui de l'APPARITION (H1 `pun`, H3 `sociale`, H6 `topical`), pas un ordre trié. Un `Dictionary<string, int>` nu n'a pas d'ordre contractuel : le carnet porte un ordre explicite (liste des formes vues + table des comptes, comme dans l'amorce).
- Culture (mesuré sur le siège ai-01 le 31/12) : la première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque formatage passe `CultureInfo.InvariantCulture` ; chaque cellule qui utilise `CultureInfo` porte `using System.Globalization;`. Aucune décimale n'est imprimée — l'exigence reste posée pour un exercice complété par l'étudiant.
- Avertissements nullable : aucune sortie ne porte `CS8632`. Toute cellule qui annote un type référence avec `?` commence par `#nullable enable` (cellules 2, 8, 15, 17) ; sinon le `?` est retiré. La directive d'une cellule ne porte PAS sur les suivantes (mesuré).
- Tolérances : aucune (entiers, booléens, textes) — exactitude EXACTE face aux sorties committées.
- Structure : mêmes cellules que la source, mêmes indices et mêmes types (20 cellules : 13 markdown, 7 code ; ni ajout ni retrait, scellé par twin-parity) ; les `using`, les constantes de formatage, les `record` et les fonctions nommées s'écrivent dans la première cellule de code, avant leur premier usage, sans sortie propre. Chaque nom de haut niveau est déclaré UNE fois (le noyau `.net-csharp` partage un seul espace de noms).
- Pas de bannière d'environnement : la première cellule de code commence par le commentaire de la source ; le jumeau déclare ses `using` et la culture juste APRÈS ce commentaire (forme mesurée sur Compression-11 : commentaire, puis `using`, puis culture, puis les données), et les lignes que la source IMPRIME dans cette cellule restent, à l'identique, dans le même ordre.
- Noms et énoncés : les identifiants de la source (`exemples`, `mon_etiquetage`, `cles`, `accord_binaire`, `accord_typologique`, `par_forme`, `DECLENCHEURS`, `justes`, `table_croisee`, `pilote`, `resultat`) sont conservés quand ils sont des identifiants C# valides — en snake_case, comme dans le jumeau Compression-11 livré (mesuré). Aucune API Python n'est nommée dans un commentaire ni dans une consigne : ni `Counter`, ni `dict(`, ni `len(`, ni `def `, ni f-string, ni `None` dans un commentaire C#. Les consignes se réécrivent avec les objets C# : `def baseline_lexicale(texte)` devient « la méthode `baseline_lexicale` », `Counter` devient « un comptage par forme », `{forme: {'humour': n, 'temoin': n}}` devient « un dictionnaire de dictionnaires `Dictionary<string, Dictionary<string, int>>` », `None` devient `null` ou « l'absence de forme ». Les commentaires nomment les objets que le carnet fournit déjà — jamais un identifiant absent du code. Le commentaire de la cellule 17 conserve le nom de la fonction que l'étudiant doit écrire (`choisir_pilote`, nom de la source) et en décrit l'arité EN MOTS (un booléen « témoins », une chaîne « licence », un entier « taille ») sans déclarer de type nouveau : un `Candidat` ajouté au carnet serait une solution partielle donnée à l'étudiant. Deux mentions d'API Python sont réécrites dans la prose : la cellule 14 (« … utilise `Counter` ») → « … compte les formes manuellement » ; les commentaires des cellules 2 et 5 → la forme C# (`null` pour l'absence de forme, une étiquette par clé).
- Liens entrants (mesuré sur `origin/main`) : (1) page Python, cellule 0, ligne mesurée `**Navigation** : [jumeau Rust](Humor-01-humor-intro-Rust.ipynb)` → ajouter à la suite le lien vers `Humor-01-humor-intro-CSharp.ipynb`, en minuscule comme le mot que la page emploie déjà (`jumeau Rust`) et comme la forme ` · [jumeau C#](…)` des README voisins de `Compression/` (mesurée) ; (2) jumeau C#, cellule 0 : reprendre la ligne du jumeau Rust `**Navigation** : [Index](README.md) | [<< Humor-01-humor-intro](Humor-01-humor-intro-Python.ipynb)` et y ajouter le lien Rust, sous la forme des jumeaux C# livrés (mesurée sur Compression-11) : `**Navigation** : [Index](README.md) | [Jumeau Python](Humor-01-humor-intro-Python.ipynb) | [jumeau Rust](Humor-01-humor-intro-Rust.ipynb)` ; (3) `README.md` du dossier `HumorDetection/`, ligne 17 (carnet 01) : ajouter ` · [jumeau C#](Humor-01-humor-intro-CSharp.ipynb)` à la suite du lien Rust, dans la même cellule du tableau — un lien seul, aucune autre ligne ajoutée ni déplacée ; (4) aucune cellule de code du jumeau Rust n'est touchée.
- Cellule par cellule (mesuré, arbre `a34bf2e0b5`) : la table dit ce qu'attend chaque cellule ; en plus — la cellule 2 tronque à 72 caractères (`texte[:72]`) et remplace une forme absente par `témoin` (opérateur `or` : une chaîne vide serait remplacée aussi) ; la cellule 5 compare deux `None` comme égaux (accord typologique 10/10) ; la cellule 9 affiche un dictionnaire dont l'ordre des clés est celui d'apparition ; la cellule 12 compte ses verdicts (échecs : H2, H5, H6, H7) ; les cellules 8, 15 et 17 sont des stubs. Ordre des sorties : les deux lignes d'accord D'ABORD, puis la boucle de désaccord (jamais déclenchée ici, mais son code doit être correct).
- Fiche de paire (#34219) : `scripts/notebook_tools/twin_pairs.d/humor-01-humor-intro-c.yaml` — `parity_level: semantic`, `engines:` par côté (`engine: "code du carnet"` ; Python « bibliothèque standard Python seule », C# « .NET seul : aucun paquet NuGet, aucun appel à Python »), `implementation_independence: independent-rewrite`, `known_differences:` (formes `repr` rendues par des fonctions nommées, `Counter` → comptage manuel, `None` → `null`). Schéma de référence : `compression-11-hutter-banc-intelligence-c.yaml` (PR CoursIA#36104). Aucune fiche n'existe pour Humor-01 sur `origin/main` (mesuré) : celle-ci est créée par le portage.
- Attestation : après relecture et re-exécution, `python scripts/notebook_tools/check_twin_parity.py --update --pair "Humor-01-humor-intro C#" --by myia-ai-01:vllm` écrit `scripts/notebook_tools/twin_pairs.d/humor-01-humor-intro-c/0001-<date>-myia-ai-01-vllm.yaml` (`date`, `by`, `python_sha`, `csharp_sha`, `content_python_sha`, `content_csharp_sha`) ; l'organe lit le carnet à HEAD, puis commit ; une paire à la fois, après l'audit.
- Comparaison EXÉCUTÉE : les sorties sont celles de la source, recalculées ; une sortie qui dit « non mesuré » ou « aucune comparaison exécutée » est un rejet.
- Bibliothèques nommées avant l'écriture : la source n'utilise que la bibliothèque standard Python — elle importe `collections` (classe `Counter`) et rien d'autre (mesuré : une seule racine d'import). Aucune n'a d'équivalent NuGet à qualifier (carte `docs/reference/dotnet-ecosystem-map.md`, CoursIA #34786) : accrétion from scratch — BCL seule, aucun `#r`, aucun `#load`, aucun NuGet, aucun pont Python.NET.
- Exécution intégrale `.net-csharp`, zéro erreur, `git diff --check` propre, aucun avertissement nullable ; `CATALOG-STATUS` conservé. Grain clos sur une PR vérifiée.

Dépendances mesurées : `collections` (`Counter`) — bibliothèque standard Python, aucun équivalent NuGet ; comptage manuel en BCL dans le jumeau

---

*Depot depuis la spec a blanc : inventaire de cellules extrait VERBATIM du carnet source (blob `67710c18c6a49216cd9046f06097e18c98d35ca3`, inchangé ; arbre `origin/main` = `0d502c30deae7abcf1201c031fbb1e7563c63653` au moment de la relecture) ; aucune valeur numerique n'est affirmee par ce depot. Archetype indicatif, equivalents C# a affiner par le producteur.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
