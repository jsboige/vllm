[SPEC-DRAFT] AIEngine-03b-Auditer-un-formulaire-conditionnel : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb`

Spec portage C# -- AIEngine-03b — Auditer un formulaire conditionnel : l'état que vous ne voyez pas (formulaire WordPress à logique conditionnelle, vu comme une machine à états) (lot C# · vllm n°40)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36118

## Objet

Jumeau C# du carnet `AIEngine-03b-Auditer-un-formulaire-conditionnel` : un formulaire WordPress à logique conditionnelle, dont les champs apparaissent ou disparaissent selon les réponses antérieures, est une machine à états ; le carnet l'énumère (13 chemins terminaux), chiffre son coût LLM (8 chemins sur 13) et repère le champ mort (0/13).

**Périmètre mesuré de la source** (9 cellules de code, lues une à une) : la source n'importe que la **bibliothèque standard Python** — `collections.Counter` (cellule 14) et `math` (cellule 14, **importé mais jamais utilisé**) ; **aucune racine d'import tierce**, **aucune lecture de fichier**, **aucun appel de service**, **aucun accès réseau**, **aucune clé**, **aucune figure** (aucune sortie `image/*`, aucun `plt.`), **aucun tirage aléatoire**. La page est une transcription *déclarée* de la version Pro d'AI Engine : rien n'est mesuré sur une instance vivante, il n'y a donc rien à porter de ce côté. Le jumeau refait le même parcours (36 cellules, 9 de code) avec la **bibliothèque standard .NET seule** — aucun paquet NuGet, aucun `#r`, aucun pont Python.NET — et rend les **mêmes sorties, caractère par caractère**.

**La difficulté propre à ce portage** : la source imprime des formes `repr` de Python que .NET ne produit pas spontanément — `('true',)`, `('in', 'genre', ('prose', 'essai'))`, `('eq', 'deja_edite', True)`, `{'courriel': 'auteur@valmont.org', 'genre': 'prose', …}`, et les booléens `True` / `False`. Ces formes sont **la sortie du carnet**, pas un détail : elles sont ce que la page Python committée affiche. Le jumeau les reconstruit explicitement, par un formateur `Py` (repr d'une valeur, repr d'un tuple — avec la virgule du singleton —, repr d'un dictionnaire dans l'ordre d'insertion) et par un `ToString()` explicite du type `Condition` (un `record` redéfinit son `ToString()` : le généré ne le remplace pas). **Reconstruction prouvée par l'amorce exécutée (§ Amorce), pas supposée.**

- Source Python : `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb` (36 cellules, 9 code ; blob `ab7722f0f046c9050827357881265fccf409d336` sur `origin/main`)
- Cible C# : `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/03-Functional/03-2-Forms/AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb` (à créer)
- Noyau canonique : `.net-csharp` ; toutes les cellules de code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 6 | `# Aucune dependance externe. Tout est en memoire.` | fixture + types | le dictionnaire de 7 champs devient `Formulaire.Champs` (une `List<Champ>` **ordonnée** : l'ordre de déclaration est le contrat du carnet) ; l'affichage est **identique**, tuple par tuple |
| 10 | `def condition_satisfaite(cond, reponses):` | fonction + sanity check | `Moteur.condition_satisfaite(Condition, Chemin)` ; les quatre lignes du sanity check rendent `True` / `False` — forme Python, jamais `true` / `false` |
| 11 | `def enumerer_chemins(formulaire):` | énumération | `Moteur.enumerer_chemins(List<Champ>) → List<Chemin>` ; un chemin est une liste d'affectations ordonnée ; la réponse absente est **une absence**, pas un `null` sentinel |
| 14 | `from collections import Counter` | comptage | `Counter` n'a **pas** d'équivalent BCL : un `Calcul.Compter(IEnumerable<int>)` maison, clés **triées** comme `sorted(Counter)` ; `import math` est **inutilisé** → il disparaît (le codeur le note en un commentaire) |
| 18 | `def cout_llm(chemin, formulaire):` | coût | `Moteur.cout_llm(Chemin, List<Champ>)` ; les deux chemins à double appel s'impriment en **repr de dictionnaire** (`Py.Dictionnaire`), dans l'ordre d'affectation |
| 22 | `# Verifions a la main : note_lecture apparait-il dans un seul chemin ?` | visibilité | comptage de présence par champ ; `False` et `True` en forme Python ; le marqueur `  <-- CHAMP MORT` est un LIBELLÉ, pas un calcul |
| 29 | `def compter_par_longueur(formulaire):` | exercice | stub compilable, `// TODO etudiant`, rend `null` (`Dictionary<int, int>?`) |
| 31 | `def regrouper_par_cout(formulaire):` | exercice | stub compilable, `// TODO etudiant`, rend `null` (`Dictionary<int, List<Chemin>>?`) |
| 33 | `def champs_jamais_visibles(formulaire):` | exercice | stub compilable, `// TODO etudiant`, rend `null` (`List<string>?`) |

Les 27 cellules markdown sont reprises telles quelles, aux exceptions près (§ Acceptation, § Énoncés).

## Amorce du spécifieur

Écrite et exécutée une fois sous `.net-csharp` par le spécifieur, **avant** que la page parte au codeur ; une page sans amorce exécutée ne part pas au codeur (spec de portage, ligne 6 bis).

- `#r` de tête, épinglés : sans objet — BCL seule.
- Types centraux : sept types, tous déclarés dans la **première cellule de code** (avant leur premier usage, sans produire de sortie) : `Py` (représentation), `Condition` (un `record` à trois champs : opérateur, champ antérieur, valeur), `Champ` (nom, condition, valeurs, action), `Chemin` (les affectations d'un chemin, dans l'ordre), `Formulaire` (les sept champs), `Moteur` (évaluation, énumération, coût), `Calcul` (comptage, arrondi). La source n'a aucun type nommé, seulement un dictionnaire et trois fonctions : ces types sont l'équivalent direct de ses structures de données. Le `str(...)` de Python devient `Py.Of(...)`, le `str(d)` d'un chemin devient `Py.Dictionnaire(...)`, et le `ToString()` du `record Condition` porte le `repr` du tuple. L'arrondi : la source imprime `round(...)` (entier, demi-au-pair) → `Calcul.Arrondi(double)` implémente cet arrondi et renvoie un `int` (`Math.Round(x, MidpointRounding.ToEven)` est équivalent ; l'amorce a prouvé la version manuelle, c'est celle-là qui est exigée).
- Sortie observée (exécutée le 31/12 sur le siège ai-01, noyau `.net-csharp`, **.NET 10.0.16**, culture forcée à `InvariantCulture` — `CultureInfo.CurrentCulture.Name` vide, mesuré) :

  ```
  Formulaire de 7 champs.
    courriel | cond=('true',) | 1 valeurs | action=-
    genre | cond=('true',) | 3 valeurs | action=-
    nb_pages | cond=('in', 'genre', ('prose', 'essai')) | 3 valeurs | action=-
    resume_long | cond=('gt', 'nb_pages', 200) | 2 valeurs | action=llm_synthese
    deja_edite | cond=('eq', 'genre', 'prose') | 2 valeurs | action=-
    nom_editeur | cond=('eq', 'deja_edite', True) | 1 valeurs | action=llm_verification
    note_lecture | cond=('lt', 'nb_pages', 0) | 3 valeurs | action=-

  nb_pages=40  > 200 ? False
  nb_pages=250 > 200 ? True
  genre=prose in (prose,essai) ? True
  genre=poesie in (prose,essai) ? False
  Chemins terminaux atteignables : 13
  Nombre de chemins terminaux : 13

  Distribution des longueurs (champs visibles par chemin) :
    2 champs : 1 chemin(s)
    3 champs : 2 chemin(s)
    4 champs : 4 chemin(s)
    5 champs : 4 chemin(s)
    6 champs : 2 chemin(s)

  Produit cartesien brut (si AUCUNE condition) : 108
  Avec conditions : 13 -> 12% du brut.

  Répartition des chemins par nombre d'appels LLM :
    0 appel(s) LLM : 5 chemin(s)
    1 appel(s) LLM : 6 chemin(s)
    2 appel(s) LLM : 2 chemin(s)

  Chemins invoquant AU MOINS un appel LLM : 8 / 13
    -> 62 % des chemins coûtent un appel LLM.

  Chemins à double appel LLM (2) :
    {'courriel': 'auteur@valmont.org', 'genre': 'prose', 'nb_pages': 250, 'resume_long': 'resume_a', 'deja_edite': True, 'nom_editeur': 'editeur_x'}
    {'courriel': 'auteur@valmont.org', 'genre': 'prose', 'nb_pages': 250, 'resume_long': 'resume_b', 'deja_edite': True, 'nom_editeur': 'editeur_x'}

  note_lecture present dans au moins un chemin : False

  Visibilite de chaque champ :
    courriel : 13 / 13 chemins
    genre : 13 / 13 chemins
    nb_pages : 12 / 13 chemins
    resume_long : 6 / 13 chemins
    deja_edite : 8 / 13 chemins
    nom_editeur : 4 / 13 chemins
    note_lecture : 0 / 13 chemins  <-- CHAMP MORT
  ```

- **Comparaison EXÉCUTÉE** (comparaison programmée des sorties de l'amorce aux sorties committées de la page source, sur `origin/main`) : les **9 sorties committées** des cellules de code de la source sont **présentes caractère par caractère** dans la sortie de l'amorce, après normalisation des fins de ligne (`CRLF → LF` ; le noyau écrit `CRLF` sur Windows, les sorties committées de la page — et celles du jumeau Rust de la même page — sont en `LF`). Les cellules 6, 10, 11, 14, 18 et 22 ont une sortie non vide ; les cellules 29, 31 et 33 (stubs) ont une sortie vide, comme dans la source.
- **Chiffres à ne PAS recopier d'une sortie** : `13`, `108`, `12`, `62`, `5 / 6 / 2`, `8 / 13`, `13 / 13`, `12 / 13`, `6 / 13`, `8 / 13`, `4 / 13`, `0 / 13` sont des **SORTIES**, jamais des constantes ; les seules constantes du carnet sont les sept champs du fixture (conditions et valeurs). Aucun de ces nombres ne s'écrit en dur, ni dans une assertion, ni dans une valeur par défaut.
- **Deux pièges révélés par l'amorce** (le premier a fait échouer la première exécution) : (1) une classe qui hérite de `List<T>` **n'hérite pas** des constructeurs de `List<T>` — la copie de chemin (`new Chemin(autre)`) impose un constructeur explicite (erreur `CS1729` sinon) ; (2) le noyau `.net-csharp` partage **un seul espace de noms** entre toutes les cellules : un type déclaré dans une cellule est visible dans les suivantes, et une variable de haut niveau **survit d'une cellule à l'autre** (amorce, cellule 4 : la variable déclarée en cellule 2 est lue en cellule 4 → `13`). Le jumeau peut donc réutiliser `chemins` de la cellule 11 dans les cellules 14, 18 et 22, comme la source ; si le codeur déclare `chemins` dans plusieurs cellules, il **encadre** le corps de la cellule dans un bloc `{ … }` (portée distincte) pour éviter un conflit de redéclaration.
- Documentation d'API : [`IFormatProvider`](https://learn.microsoft.com/dotnet/api/system.iformatprovider) et [`CultureInfo.InvariantCulture`](https://learn.microsoft.com/dotnet/api/system.globalization.cultureinfo) sur learn.microsoft.com ; conventions du dépôt (mesurées sur `origin/main`) : le **jumeau Rust de la même page** (`AIEngine-03b-Auditer-un-formulaire-conditionnel-Rust.ipynb`, même dossier), qui imprime déjà ces formes (`Valeur` / `Condition` / `dictionnaire`, `booleen()` pour `True` / `False`, un `compteur()` trié, un `arrondi()` demi-au-pair) et **garde les noms de la source** (`condition_satisfaite`, `enumerer_chemins`, `cout_llm`, `compter_par_longueur`).

## Acceptation

- Rejouer les MÊMES entrées que la source et retrouver les MÊMES valeurs : chaque quantité affichée est CALCULÉE et AFFICHÉE par la cellule du jumeau (sortie réelle), jamais comparée en dur à une valeur du jumeau Python. Aucun échafaudage de vérification de parité dans le carnet (CoursIA#31679) : pas d'assertion contre une sortie du jumeau, pas de renvoi à un numéro de cellule de la source, pas de `throw` de contrôle qui empêcherait l'apprenant de changer un paramètre. La parité vit HORS du carnet — attestation `scripts/notebook_tools/twin_pairs.d/` et garde `twin-parity-changed`.
- ALÉA (mesuré) : aucun appel de générateur aléatoire dans les cellules de code de la source ; aucun tirage dans le jumeau.
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*`, aucun `plt.`) ; le jumeau n'en trace pas davantage ; **aucun `record PlotSvg`, aucun appel `Formatter`**.
- Fratrie (mesuré) : premier jumeau C# de la sous-série `AI-Engine-WordPress` — aucun fichier `-CSharp.ipynb` dans l'arbre `MyIA.AI.Notebooks/GenAI/Plateformes-Conversationnelles/AI-Engine-WordPress/` sur `origin/main`. Le jumeau Rust de la même page donne les conventions de ce carnet.
- Les données et références que le jumeau Python AFFICHE et que le carnet C# reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, jamais les désigner par un numéro de cellule de la source. Cas particulier : la sortie committée du carnet voisin `AIEngine-03-Administrer-les-formulaires-Python.ipynb` (0 balise `<input>` pour 3 blocs `<p>`) reste une citation ; en revanche le 108 est **recalculé** par le jumeau.
- Les exercices deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ ; les consignes et les indices de la source sont conservés. Cellule 29 : `compter_par_longueur(List<Champ> formulaire)` rend `Dictionary<int, int>?` ; cellule 31 : `regrouper_par_cout(List<Champ> formulaire)` rend `Dictionary<int, List<Chemin>>?` ; cellule 33 : `champs_jamais_visibles(List<Champ> formulaire)` rend `List<string>?`. Les trois rendent `null` (la source rend `None`) et les trois cellules de stub **n'impriment rien** — leur sortie committée est vide ; si le codeur montre l'appel, il l'encadre dans un bloc et l'ignore, sans produire de ligne.
- Les trois fonctions du moteur **gardent le nom de la source et son arité minimale** — ce sont des identifiants C# valides, et la prose des cellules 26 et 27 les cite tels quels : `condition_satisfaite(Condition cond, Chemin reponses)`, `enumerer_chemins(List<Champ> formulaire)`, `cout_llm(Chemin chemin, List<Champ> formulaire)`, méthodes publiques statiques de la classe `Moteur` (appelées `Moteur.enumerer_chemins(…)` depuis les autres cellules). Le jumeau Rust de la page garde ces mêmes noms (mesuré). **Aucun renommage** (`Satisfaite`, `Enumerer`, `CoutLlm`) : un nom cité par la prose et absent du code C# est un rejet.
- Formatage : l'espace avant `%` est **décidé par la source** : `Avec conditions : 13 -> 12% du brut.` (aucune espace) et `  -> 62 % des chemins coûtent un appel LLM.` (une espace). Les booléens s'impriment `True` / `False`. Les entiers s'impriment en base 10 sans séparateur de milliers. Aucune valeur flottante n'est imprimée : les deux seuls pourcentages sont des entiers issus d'un arrondi.
- Culture (mesuré sur le siège ai-01 le 31/12) : la première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque cellule qui utilise `CultureInfo` porte `using System.Globalization;` ; chaque formatage passe `CultureInfo.InvariantCulture` explicitement.
- Avertissements nullable : aucune sortie ne porte `CS8632`. Toute cellule qui annote un type référence avec `?` commence par `#nullable enable` ; sinon le `?` est retiré.
- Tolérances : **toute valeur affichée est un entier** (les deux pourcentages sont des résultats d'arrondi) → asserte EXACTEMENT ; aucune tolérance flottante n'est nécessaire et aucune ne doit être introduite. Les lignes de texte s'assertent mot pour mot.
- Structure : mêmes cellules que la source (**36 cellules, mêmes indices, mêmes types** ; le portage ne peut ni ajouter ni retirer de cellule, scellé par twin-parity) ; les `using`, la culture et les types nommés s'écrivent dans la première cellule de code, avant leur premier usage, sans produire de sortie propre (les lignes que la source IMPRIME dans cette cellule restent, à l'identique, dans le même ordre). Chaque nom de haut niveau est déclaré UNE fois dans le carnet (le noyau `.net-csharp` partage un seul espace de noms entre toutes les cellules). Pas de bannière d'environnement dans la source : la première cellule de code commence par `# Aucune dependance externe. Tout est en memoire.` (commentaire traduit en `//`) ; le jumeau n'ajoute aucune ligne d'environnement et déclare ses `using`, sa culture et ses types APRÈS ce commentaire.
- Énoncés et commentaires de stub : les cellules markdown d'exercice et les commentaires des cellules de stub nomment les objets C# que le carnet fournit déjà (`Condition`, `Champ`, `Chemin`, `Formulaire.Champs`, `Moteur.enumerer_chemins`, `Moteur.cout_llm`, `Calcul.Compter`) — jamais une construction Python (`lambda`, `len(`, `dict(`, `def `, `str(`, `collections.Counter`) ni un identifiant absent du code C#. **Sept réécritures de prose sont EXIGEES, et sept seulement** : (1) cellule 4, « (pas de `lambda`) » → « (pas de fonction en ligne) » ; (2) cellule 4, « une **action** — `None` (rien) ou un identifiant d'action LLM » → « une **action** — `null` (rien) ou un identifiant d'action LLM » ; (3) cellule 7, « (une lambda par champ) » → « (une fonction par champ) », « Une condition en lambda serait » → « Une condition en fonction serait », « les champs référencés par une lambda » → « les champs référencés par une fonction » ; (4) cellule 26, « Les stub sont à compléter — `return None` ou `pass`. » → « Les stub sont à compléter — `return null`. » ; (5) cellule 27, « les trois stubs se terminent par `return None` et laissent leurs sorties vides » → « … par `return null` et laissent leurs sorties vides » ; (6) cellule 28, « qui renvoie un dict `{longueur: nombre_de_chemins}` » → « qui renvoie un dictionnaire `Dictionary<int, int>` » ; (7) cellule 30, « qui renvoie un dict `{cout: [chemins]}` » → « qui renvoie un dictionnaire `Dictionary<int, List<Chemin>>` ». Une consigne qui dit `return None` dans la source dit `return null` dans le jumeau. Le reste de la prose (27 cellules markdown) est repris **verbatim** — y compris les citations de `enumerer_chemins` et `condition_satisfaite` (cellule 26) et de `cout_llm` (cellule 27), qui existent telles quelles dans le code C#. **Commentaires de code — trois réécritures ancrées, ni une de plus** : (a) cellule 6, les deux lignes de la grammaire qui nomment l'accès Python `reponses.get(champ, 0) > val` et `reponses.get(champ, 0) < val` prennent la forme de l'accès du code C# — `reponses.Get(champ, 0) > val` et `reponses.Get(champ, 0) < val` — et la classe `Chemin` définit cette méthode `Get(string champ, object defaut)` ; les lignes `reponses[champ] == val` et `reponses[champ] dans le tuple` restent (un indexeur `this[string champ]` sur `Chemin`) ; (b) cellule 29, le commentaire `# TODO : utiliser enumerer_chemins() et regrouper par len(chemin).` devient `// TODO : utiliser Moteur.enumerer_chemins() et regrouper par la longueur de chaque chemin.` (jamais `len(`) ; (c) les docstrings `"""…"""` des cellules 10, 11, 18, 29, 31 et 33 deviennent des commentaires `//` de même sens, sans identifiant Python (`{longueur: nb_chemins}` se lit « un dictionnaire : longueur → nombre de chemins »). Les commentaires `TODO` des cellules 31 et 33 gardent leurs mots (`enumerer_chemins()` et `cout_llm()` existent en C#).
- Liens entrants (mesurés sur `origin/main`) : (1) barre de navigation du carnet Python source (cellule 0, markdown seul) : à la suite de `**Jumeau Rust** : [jumeau Rust](AIEngine-03b-Auditer-un-formulaire-conditionnel-Rust.ipynb)`, ajouter ` | **Jumeau C#** : [jumeau C#](AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb)` — la forme mesurée de cette barre : `**Jumeau Rust** : [jumeau Rust](…)` ; (2) barre de navigation du jumeau C# lui-même (cellule 0, markdown seul) : `**Jumeau Python** : [jumeau Python](AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb) | **Jumeau Rust** : [jumeau Rust](AIEngine-03b-Auditer-un-formulaire-conditionnel-Rust.ipynb)` — les deux mots sont ceux qu'emploie la barre de la page voisine (mesuré) — suivie, sous le titre, d'une ligne « > C# — portage depuis `AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb` », sur le modèle de la ligne « > Python — source du portage : … » du jumeau Rust ; (3) `README.md` du dossier `03-Functional/03-2-Forms/` : dans la **ligne du tableau « Parcours principal »** (rang 3), la cellule « Pour approfondir » se lit `[Auditer un formulaire conditionnel](AIEngine-03b-Auditer-un-formulaire-conditionnel-Python.ipynb) · [jumeau Rust](AIEngine-03b-Auditer-un-formulaire-conditionnel-Rust.ipynb)` — lui ajouter ` · [jumeau C#](AIEngine-03b-Auditer-un-formulaire-conditionnel-CSharp.ipynb)`, un seul lien, dans la même phrase, aucune autre ligne ajoutée ni déplacée. `COURSE_CATALOG.generated.json` / `.md` de la racine sont **générés** : ils ne s'éditent pas à la main. (4) Le jumeau **Rust** de la page n'est pas dans le périmètre : ni sa barre ni ses cellules ne changent (forme mesurée sur le lot n°39 : la barre du jumeau Rust de Compression-11 est inchangée par la PR CoursIA#36104).
- Formes imprimées : une valeur affichée garde la FORME de la source ; le `ToString()` implicite d'un type composite n'est JAMAIS une sortie ; le `ToString()` généré du `record Champ` ne doit jamais apparaître — seul celui de `Condition` est surchargé, et `Py.Of` / `Py.Dictionnaire` produisent les autres formes.
- La comparaison est EXÉCUTÉE et ses données sont NON VIDES : une cellule de code dont la sortie dit « non mesuré », « non attesté », « non recalculé » ou « aucune comparaison exécutée » est un rejet, sans exception.
- Bibliothèques nommées avant l'écriture. La source n'utilise que la bibliothèque standard Python : `collections.Counter` (cellule 14) et `math` (cellule 14, importé mais inutilisé). `collections` n'a pas d'équivalent NuGet à qualifier (carte `docs/reference/dotnet-ecosystem-map.md`, CoursIA #34786) et n'en a pas besoin : `Calcul.Compter` est écrit pour l'occasion ; `math` disparaît, le carnet n'utilisant aucune fonction mathématique. Ce portage est donc une accrétion from scratch — bibliothèque standard .NET seule — aucun `#r`, aucun `#load`, aucun paquet NuGet, aucun pont Python.NET. La source n'a ni tirage, ni lecture de fichier, ni figure, ni dépendance à un moteur externe : le jumeau n'en a pas davantage.
- Ce que la source fait, cellule par cellule (mesuré sur `origin/main` = `a34bf2e0b586da6ca3df43c3c64ce8ee950eeb79`, blob `ab7722f0f046c9050827357881265fccf409d336`) ; les sorties exactes sont dans le bloc de l'amorce : (a) Cellule 6 — construit le formulaire (7 champs, conditions en tuples, valeurs, actions) et IMPRIME huit lignes (le nombre de champs, puis sept lignes `nom | cond=… | n valeurs | action=…`) ; l'action absente s'imprime `-`, la condition s'imprime en `repr` de tuple Python, virgule du singleton comprise. (b) Cellule 10 — définit l'évaluation d'une condition et IMPRIME les quatre lignes de sanity check, booléens en forme Python. (c) Cellule 11 — définit l'énumération (si la condition est satisfaite, on se ramifie sur chaque valeur ; sinon le champ est masqué et on continue) et IMPRIME le nombre de chemins terminaux ; ce nombre est le résultat de l'énumération, jamais une constante. (d) Cellule 14 — IMPRIME le nombre de chemins, la distribution des longueurs (cinq lignes `n champs : k chemin(s)`, clés triées), le produit cartésien brut et le pourcentage arrondi demi-au-pair, sans espace avant `%`. (e) Cellule 18 — IMPRIME la répartition des coûts, le décompte des chemins payants, le pourcentage, puis les DEUX chemins à double appel, chacun en `repr` de dictionnaire (clés entre apostrophes, valeurs en `repr`, `True` pour le booléen, dans l'ordre d'affectation). (f) Cellule 22 — IMPRIME le booléen de présence, puis la visibilité des sept champs (`n / 13 chemins`), le champ mort portant le suffixe `  <-- CHAMP MORT`. (g) Cellules 29, 31 et 33 — trois stubs d'exercice : squelette compilable, `// TODO etudiant`, la fonction rend `null`, la cellule **n'imprime rien**.
- Fiche de paire (schéma des entrées nouvelles, #34219) : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, `engines:` par côté (`engine: "code du carnet"` ; `entry` : Python « bibliothèque standard seule », C# « bibliothèque standard .NET seule », Rust « bibliothèque standard seule »), `implementation_independence: independent-rewrite` — la forme de `scripts/notebook_tools/twin_pairs.d/chaines-02-born-unitarite-incertitude.yaml` sur `origin/main`. `known_differences` nomme les écarts d'idiomes : les `repr` de Python (tuple, dictionnaire, booléen) reconstruits par `Py`, l'arrondi demi-au-pair, et l'insertion des groupes de milliers (absente ici : aucune valeur affichée n'est un grand entier formaté).
- Exécution intégrale `.net-csharp`, zéro erreur, `git diff --check` propre, aucun avertissement nullable introduit ; `CATALOG-STATUS` conservé. Le grain est clos sur une PR vérifiée, pas sur une tentative.

Dépendances mesurées : `collections` (bibliothèque standard Python, réimplémenté en BCL) ; `math` (bibliothèque standard Python, importé mais inutilisé) ; aucune racine tierce, aucune lecture de fichier, aucun appel de service, aucun accès réseau, aucune figure, aucun tirage aléatoire.

---

*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `origin/main` (arbre `a34bf2e0b586da6ca3df43c3c64ce8ee950eeb79`, blob `ab7722f0f046c9050827357881265fccf409d336`) ; ce depot n'affirme aucune valeur numerique par lui-meme. Archetype = classification indicative, equivalents C# a affiner par le producteur. Amorce executee le 31/12 sur le siege ai-01, noyau .net-csharp, .NET 10.0.16, culture invariante.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
