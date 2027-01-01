[SPEC-DRAFT] ANALYSE-14-Euler-Navier-Stokes : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb`

Spec portage C# -- ANALYSE-14-Euler-Navier-Stokes — ANALYSE-14 : Euler et Navier–Stokes — capstone : portée, limites et non-claims (lot C# · vllm n°41)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36371

## Objet

Jumeau C# du carnet ANALYSE-14-Euler-Navier-Stokes : le **capstone** du dossier ANALYSE-14 (la portée, les limites et les non-claims d'une reproduction pinée de `openai/NavierStokesAndEuler`). La page est **prose d'abord** : sur ses 19 cellules, **4 sont de code** (mesuré sur `origin/main`, HEAD `16f908959`) et 15 sont du markdown ; le code ne fait que **classer des énoncés** — un exemple guidé (cellule 9) et trois exercices intégrateurs (cellules 11, 13, 15) qui portent chacun un stub `None` / `TODO etudiant`.

Mesures faites cellule par cellule sur la source : **aucune importation** (les quatre cellules de code n'importent rien — le prérequis `json`, `re`, `numpy`, `matplotlib` de la cellule 1 est un reste de prose, jamais appelé), **aucune figure**, **aucun tirage aléatoire**, **aucune lecture de fichier**, **aucun appel réseau**, **aucune mesure du temps**. Le portage est donc **sans tolérance** : toutes les valeurs imprimées sont exactes.

La difficulté propre de cette page n'est pas un calcul mais **la forme imprimée**. Python rend une liste de chaînes `['etabli', 'non-claim']` (simples quotes, séparateur `, `), un dictionnaire de booléens `{'processus_termine': True, 'empreinte_concorde': True, 'confinement_verifie': False, 'aucun_orphelin': True}`, et les booléens `True` / `False`. Ces formes passent par des **fonctions nommées** du carnet (`Formes.ListeDeChaines`, `Formes.DictionnaireFeuilles`, `Formes.Booleen`) ; le `ToString()` implicite d'un type composite n'est JAMAIS une sortie. Le tri des énumérations est **calculé** (`Array.Sort(…, StringComparer.Ordinal)`), jamais recopié.

Prose reprise intégralement, à **neuf exceptions**, chacune ancrée à sa cellule et mesurée sur le jumeau Rust de CETTE page (les 8 cellules markdown qui diffèrent entre le Python et le Rust, plus la cellule 16 qui porte deux écarts) :
(1) **cellule 0** — barre de navigation : la forme du jumeau Rust, une seule ligne, `Python — source du portage : [ANALYSE-14-Euler-Navier-Stokes-Python.ipynb](ANALYSE-14-Euler-Navier-Stokes-Python.ipynb)` entre `· [Sous-série ANALYSE](README.md)` et `· Issue [#15400]`;
(2) **cellule 1** — prérequis : `Python 3.10+ (`json`, `re`, `numpy`, `matplotlib`) ;` → `.NET 8+ (BCL) ;` (forme du jumeau C# du dossier voisin, `ANALYSE-14d-Chronologie-Navier-Stokes-CSharp`) ;
(3) **cellule 2** — barre « Navigation vers les accrétions » : le lien `| [jumeau Rust](ANALYSE-14-Euler-Navier-Stokes-Rust.ipynb)` **disparaît** (forme du jumeau Rust de CETTE page, qui ne se mentionne pas lui-même) ;
(4) **cellule 10** — consigne de l'exercice 1 : `Remplir le dictionnaire `reponses` : une valeur par numéro, choisie dans `{"etabli", "non-claim"}`.` → `Remplir `resultat` : la liste des six couples (numéro, valeur), triée par numéro, une valeur par numéro choisie dans `{ "etabli", "non-claim" }`.` (forme du jumeau Rust, littéral d'énumération réécrit en forme C#) ;
(5) **cellule 12** — consigne de l'exercice 2 : `Remplir le dictionnaire `ecarts` : une valeur par lettre, choisie dans `{"portee", "enonce", "arbitrage"}`.` → `Remplir `resultat` : la liste des trois couples (lettre, écart), triée par lettre, une valeur par lettre choisie dans `{ "portee", "enonce", "arbitrage" }`.` ;
(6) **cellule 14** — indice de l'exercice 3 : `la fonction booléenne `all` prend un itérable ; pour un dictionnaire, `valeurs.values()` donne ses feuilles.` → `la conjonction des feuilles est `true` si toutes sont vraies, `false` sinon.` (forme du jumeau Rust) ;
(7) **cellule 16** — tableau « Ce que le dossier ANALYSE-14 établit » : la ligne du jumeau Rust **est conservée** (elle nomme un autre carnet, qui existe) et une ligne `| [ANALYSE-14-Euler-Navier-Stokes-CSharp](ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb) | → Jumeau C# |` est ajoutée **juste après elle** — la source fait exactement cela pour son jumeau Rust ;
(8) **cellule 16** — libellé du lien « Pour aller plus loin » : `docs/leiden-declaration-position.md` → `docs/cadrage/leiden-declaration-position.md` (la cible ne change pas ; forme du jumeau Rust) ;
(9) **cellule 18** — phrase de clôture ajoutée : `Ce carnet C# rejoue le même fil pédagogique que son jumeau Python.` (analogue de celle du jumeau Rust).

Les sept autres cellules markdown (3, 4, 5, 6, 7, 8, 17) sont reprises **mot pour mot** ; la cellule 17 ne diffère du jumeau Rust que par une fin de ligne (mesuré).

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-Python.ipynb` (19 cellules, 4 de code — mesuré sur `origin/main` = `16f9089590802ea3b10a4b0bdf8e415a290d4bec`, blob `94046f9694bfaface111dc7a920366a255a957f8`, introduit par le commit `086380f640c64dea9b53ad19cc90f8d42f241dc9`)
- Jumeau Rust (modèle de portage, **hors périmètre**) : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-Rust.ipynb` (blob `084934a431b1638250e9d997dad8857549e73a18`)
- Cible C# : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb` (à créer)
- Noyau canonique : `.net-csharp` ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# ANALYSE-14 : Euler et Navier–Stokes — capstone : portée, limites et non-claims` | barre de navigation (markdown) | la ligne de navigation **du jumeau Rust de cette page** (exception 1) ; la cellule reste du markdown, elle ne produit aucune sortie |
| 1 | `## Objectifs, prérequis et durée` | markdown | repris mot pour mot, **sauf** le prérequis (exception 2) ; aucune cellule de code |
| 2 | `## Plan` | barre « Navigation vers les accrétions » (markdown) | repris **sans** le lien vers un jumeau (exception 3) ; c'est ici que le carnet **Python** reçoit le lien entrant `[jumeau C#]` |
| 9 | `# Exemple guide : classifier un enonce temoin a partir des tableaux 1.1 et 1.2.` | démonstration | la classe `Formes` (formes rendues), la culture invariante, l'énumération `VERDICTS`, la fonction locale `enonce_temoin()` et les deux `Console.WriteLine` ; **deux lignes** imprimées, identiques |
| 10 | `### Exercice 1 — Trier six énoncés : établi par un gate vert, ou non-claim` | énoncé d'exercice (markdown) | repris, **consigne réécrite** en objets C# (exception 4) |
| 11 | `# Exercice 1 - Trier six enonces : etabli par un gate vert, ou non-claim` | exercice | les six énoncés (`enonces`), l'énumération `LABELS` **triée par le code**, le stub `resultat` nullable ; **deux lignes** imprimées, identiques |
| 12 | `### Exercice 2 — Nommer l'écart qui manque` | énoncé d'exercice (markdown) | repris, **consigne réécrite** en objets C# (exception 5) |
| 13 | `# Exercice 2 - Nommer l'ecart qui manque dans trois raisonnements` | exercice | les trois raisonnements (`raisonnements`), l'énumération `ECARTS` **triée par le code**, le stub `resultat` nullable ; **deux lignes** imprimées, identiques |
| 14 | `### Exercice 3 — Un résumé qui dit plus que ses feuilles` | énoncé d'exercice (markdown) | repris, **indice réécrit** en objets C# (exception 6) |
| 15 | `# Exercice 3 - Un resume qui dit plus que ses feuilles (exemple joue, invente)` | exercice | le rapport jouet (`rapport_jouet`), la fonction `rederiver` qui rend `null`, le verdict nullable ; **deux lignes** imprimées, identiques |
| 16 | `## À retenir` | markdown | repris, **sauf** le tableau (exception 7) et le libellé du lien Leiden (exception 8) |
| 18 | `## Pour aller plus loin` | markdown | repris, **plus** la phrase de clôture (exception 9) |

Les cellules 3, 4, 5, 6, 7, 8 et 17 (markdown) sont reprises mot pour mot.

## Amorce du spécifieur

Écrite et exécutée une fois sous `.net-csharp` par le spécifieur, **avant** que la page parte au codeur ; une page sans amorce exécutée ne part pas au codeur (spec de portage, ligne 6 bis).

- `#r` de tête, épinglés : sans objet — BCL seule.
- Types centraux : **un type nouveau est nécessaire** — `Formes`, classe statique des formes rendues (`ListeDeChaines`, `ListeDeChainesOu`, `ListeDEntiers`, `ListeDEntiersOu`, `Booleen`, `DictionnaireFeuilles`). Aucune classe de données n'est nécessaire : les énoncés sont des tableaux de tuples nommés (`(int numero, string enonce)[]`, `(string lettre, string raisonnement)[]`, `(string nom, bool valeur)[]`), et le rapport jouet est un tuple nommé (`(string gate, bool synthese, (string nom, bool valeur)[] feuilles)`) — la forme du jumeau Rust de cette page.
- Aucun type de fraction, aucun `Counter`, aucun `numpy` : la source ne calcule **rien** de numérique (mesuré).
- Fichier d'amorce : `D:/vllm/.tmp/cyc1345/lot41/ANALYSE-14_amorce.csx`, sortie `ANALYSE-14_amorce.out`. Exécution : `export PATH="$PATH:/c/Program Files/dotnet:/c/Users/MYIA/.dotnet/tools"` puis `dotnet-script ANALYSE-14_amorce.csx` (SDK .NET 10.0.116, `dotnet-interactive` 1.0.712001, runtime .NET 10.0.16). **Résultat mesuré : exit 0, sortie stderr vide** (aucun avertissement, aucune erreur).
- Deux écarts de forme, **sans effet sur la sortie**, sont assumés et doivent être signalés dans la spec : (a) le fichier d'amorce **regroupe les `using` en tête** (C# exige les directives `using` hors de tout bloc ; dans le carnet, chaque cellule porte les siens) ; (b) il **encadre chaque cellule d'accolades**, ce qui reproduit la portée d'une cellule du noyau `.net-csharp` (la source déclare `resultat` dans les cellules 11, 13 et 15) — la classe `Formes` y est placée en fin de fichier parce que C# exige les déclarations de types après les instructions de premier niveau ; dans le carnet, `Formes` est déclarée dans la **cellule 9**.

Cellule 9 du jumeau (forme attendue dans le carnet) :

```csharp
// Exemple guide : classifier un enonce temoin a partir des tableaux 1.1 et 1.2.

using System;
using System.Collections.Generic;
using System.Globalization;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// Les deux verdicts possibles : "etabli" (mesure du gate, tableau 1.1) ou "non-claim"
// (ce qu'aucune mesure ne dit, tableau 1.2).
var VERDICTS = new[] { "etabli", "non-claim" };
Array.Sort(VERDICTS, StringComparer.Ordinal);

// L'enonce temoin et son verdict (mesure du gate, pas un non-claim).
(string enonce, string verdict) enonce_temoin() => (
    "L'artefact a ete accepte par deux noyaux independants.",
    "etabli"
);

// Lecture du tableau 1.1 : l'acceptation par les deux noyaux est une mesure du gate,
// donc cet enonce est ETABLI (il ne figure pas parmi les non-claims du tableau 1.2).
var (enonce, verdict) = enonce_temoin();

// Exige : le verdict rendu est l'un des deux verdicts de l'enumeration -- deux routes du
// jumeau comparees (l'enumeration declaree et le verdict rendu), jamais une sortie Python.
if (Array.IndexOf(VERDICTS, verdict) < 0)
    throw new InvalidOperationException("verdict rendu hors de l'enumeration des deux verdicts");

Console.WriteLine($"Enonce temoin : {enonce}");
Console.WriteLine($"Verdict : [{verdict}] -- mesure du gate (tableau 1.1), pas un non-claim (tableau 1.2).");
```

Cellule 11 du jumeau (les trois cellules d'exercice ont la même forme ; seule l'énumération et le type du couple changent) :

```csharp
// Exercice 1 - Trier six enonces : etabli par un gate vert, ou non-claim
// Etape 1 : ecrire le dictionnaire reponses, une valeur par numero
// Etape 2 : le relire en regard des tableaux des sections 1.1 et 1.2
#nullable enable

// Les six enonces a classer (exercice 1).
var enonces = new (int numero, string enonce)[]
{
    (1, "L'artefact a ete accepte par deux noyaux independants."),
    (2, "L'exposition mathematique qui accompagne l'artefact est juste."),
    (3, "Les onze declarations porteuses n'utilisent pas sorryAx."),
    (4, "L'enonce formalise est nouveau et interessant."),
    (5, "Le candidat construit est bien l'objet que le defi visait."),
    (6, "Aucun processus orphelin ne subsiste apres la mesure."),
};

// Les deux valeurs de l'enumeration (tableau 1.1 : "etabli" ; tableau 1.2 : "non-claim").
var LABELS = new[] { "etabli", "non-claim" };
Array.Sort(LABELS, StringComparer.Ordinal);

// TODO etudiant : remplacer null par la liste triee des six couples (numero, valeur).
(int numero, string valeur)[]? resultat = null;

if (resultat is null)
{
    Console.WriteLine("Exercice a completer : tri des six enonces.");
    Console.WriteLine("Valeurs attendues pour chacun : " + Formes.ListeDeChaines(LABELS));
}
else
{
    var hors_jeu = new List<int>();
    var repondus = new List<int>();
    foreach (var (numero, valeur) in resultat)
    {
        if (Array.IndexOf(LABELS, valeur) < 0) hors_jeu.Add(numero);
        repondus.Add(numero);
    }

    var manquants = new List<int>();
    foreach (var enonce in enonces)
        if (!repondus.Contains(enonce.numero)) manquants.Add(enonce.numero);
    manquants.Sort();

    foreach (var (numero, valeur) in resultat)
    {
        string enonce = "";
        foreach (var item in enonces)
            if (item.numero == numero) { enonce = item.enonce; break; }
        Console.WriteLine($"{numero}. [{valeur}] {enonce}");
    }
    Console.WriteLine("Valeurs hors enumeration : " + Formes.ListeDEntiersOu(hors_jeu, "aucune"));
    Console.WriteLine("Enonces sans reponse : " + Formes.ListeDEntiersOu(manquants, "aucun"));
}
```

Cellule 13 du jumeau — même forme, `raisonnements` (trois raisonnements, clés `A`/`B`/`C`), `ECARTS = { "portee", "enonce", "arbitrage" }`, couple `(string lettre, string ecart)`, branche `else` qui rend `Formes.ListeDeChainesOu(...)` (lettres, pas des entiers) :

```csharp
// Exercice 2 - Nommer l'ecart qui manque dans trois raisonnements
// Etape 1 : ecrire le dictionnaire ecarts, une valeur par lettre
// Etape 2 : le relire en regard des trois ecarts de la section 1.3
#nullable enable

var raisonnements = new (string lettre, string raisonnement)[]
{
    ("A", "Le theoreme d'exclusion accepte vaut pour toutes les solutions admissibles."),
    ("B", "L'enonce formalise est bien l'enonce du probleme du millenaire."),
    ("C", "Un noyau qui accepte dispense du jugement de la communaute."),
};

var ECARTS = new[] { "portee", "enonce", "arbitrage" };
Array.Sort(ECARTS, StringComparer.Ordinal);

// TODO etudiant : remplacer null par la liste triee des trois couples (lettre, ecart).
(string lettre, string ecart)[]? resultat = null;

if (resultat is null)
{
    Console.WriteLine("Exercice a completer : nommer l'ecart manquant de A, B et C.");
    Console.WriteLine("Valeurs attendues pour chacun : " + Formes.ListeDeChaines(ECARTS));
}
```

Cellule 15 du jumeau :

```csharp
// Exercice 3 - Un resume qui dit plus que ses feuilles (exemple joue, invente)
// Etape 1 : completer la fonction rederiver
// Etape 2 : comparer son resultat au champ synthese
#nullable enable

// Le rapport de l'exemple joue : sa synthese et ses feuilles, dans l'ordre du rapport.
var rapport_jouet = (
    gate: "exemple-jouet",
    synthese: true,
    feuilles: new (string nom, bool valeur)[]
    {
        ("processus_termine", true),
        ("empreinte_concorde", true),
        ("confinement_verifie", false),
        ("aucun_orphelin", true),
    });

// Conjonction des feuilles du rapport : true si toutes sont vraies, false sinon.
//
// TODO etudiant : remplacer le corps par la conjonction des feuilles.
bool? rederiver((string gate, bool synthese, (string nom, bool valeur)[] feuilles) rapport) => null;

var verdict = rederiver(rapport_jouet);

if (verdict is null)
{
    Console.WriteLine("Exercice a completer : re-derivation du verdict depuis les feuilles.");
    Console.WriteLine("Feuilles de l'exemple joue : " + Formes.DictionnaireFeuilles(rapport_jouet.feuilles));
}
```

La classe `Formes`, déclarée dans la **cellule 9** du carnet :

```csharp
/// <summary>Formes rendues comme Python les imprime.</summary>
static class Formes
{
    /// <summary>Une liste Python de chaines : ['a', 'b'] (simples quotes, separateur ", ").</summary>
    public static string ListeDeChaines(string[] valeurs)
    {
        var morceaux = new string[valeurs.Length];
        for (int i = 0; i < valeurs.Length; i++) morceaux[i] = "'" + valeurs[i] + "'";
        return "[" + string.Join(", ", morceaux) + "]";
    }

    /// <summary>Une liste Python de chaines, ou le texte de repli si elle est vide.</summary>
    public static string ListeDeChainesOu(List<string> valeurs, string vide)
    {
        if (valeurs.Count == 0) return vide;
        return ListeDeChaines(valeurs.ToArray());
    }

    /// <summary>Une liste Python d'entiers : [1, 2].</summary>
    public static string ListeDEntiers(List<int> valeurs)
    {
        var morceaux = new string[valeurs.Count];
        for (int i = 0; i < valeurs.Count; i++) morceaux[i] = valeurs[i].ToString(CultureInfo.InvariantCulture);
        return "[" + string.Join(", ", morceaux) + "]";
    }

    /// <summary>Une liste Python d'entiers, ou le texte de repli si elle est vide.</summary>
    public static string ListeDEntiersOu(List<int> valeurs, string vide)
    {
        if (valeurs.Count == 0) return vide;
        return ListeDEntiers(valeurs);
    }

    /// <summary>Un booleen comme l'imprime Python : True / False.</summary>
    public static string Booleen(bool valeur)
    {
        if (valeur) return "True";
        return "False";
    }

    /// <summary>Un dictionnaire Python : {'cle': True, 'autre': False}.</summary>
    public static string DictionnaireFeuilles((string nom, bool valeur)[] feuilles)
    {
        var morceaux = new string[feuilles.Length];
        for (int i = 0; i < feuilles.Length; i++)
            morceaux[i] = "'" + feuilles[i].nom + "': " + Booleen(feuilles[i].valeur);
        return "{" + string.Join(", ", morceaux) + "}";
    }
}
```

- **Sortie observée** (exécutée le 01/01 sur le siège ai-01, `dotnet-script`, SDK .NET 10.0.116, runtime .NET 10.0.16, culture forcée à `InvariantCulture`, `exit=0`, stderr vide) — les quatre cellules comparées sont **identiques, caractère par caractère, aux sorties commitées de la source** (comparaison faite après normalisation `\r\n` → `\n`, comme la garde `check_rust_conformance.py` ligne 153 ; script `compare_amorce.py` du lot, verdict `OK` sur les 4 cellules) :
  ```
  Enonce temoin : L'artefact a ete accepte par deux noyaux independants.
  Verdict : [etabli] -- mesure du gate (tableau 1.1), pas un non-claim (tableau 1.2).
  Exercice a completer : tri des six enonces.
  Valeurs attendues pour chacun : ['etabli', 'non-claim']
  Exercice a completer : nommer l'ecart manquant de A, B et C.
  Valeurs attendues pour chacun : ['arbitrage', 'enonce', 'portee']
  Exercice a completer : re-derivation du verdict depuis les feuilles.
  Feuilles de l'exemple joue : {'processus_termine': True, 'empreinte_concorde': True, 'confinement_verifie': False, 'aucun_orphelin': True}
  ```
- Ce que l'amorce **prouve** : (1) les **formes** — liste de chaînes `['etabli', 'non-claim']` et `['arbitrage', 'enonce', 'portee']` (simples quotes, `, `), `repr` de dictionnaire `{'processus_termine': True, …}` (booléens `True`/`False`), ordre des feuilles celui du rapport ; (2) les **tris** — les deux énumérations sont triées **par le code** (`Array.Sort` + `StringComparer.Ordinal`), jamais recopiées ; (3) les **stubs** — les trois cellules d'exercice prennent la branche `resultat is null` et rendent `null` sans jamais produire de valeur numérique (`0`) ; (4) l'**absence de sortie parasite** — aucune cellule n'imprime autre chose que ses lignes de la source ; (5) la **compilation** — exit 0, aucune erreur, aucun avertissement (stderr vide).
- Ce que l'amorce **ne prouve pas** (à faire par le codeur) : les liens entrants, la ligne du README, les neuf exceptions de prose, la relecture des sept cellules markdown reprises mot pour mot, et l'exécution sous le **noyau `.net-csharp`** lui-même (l'amorce a été exécutée sous `dotnet-script` ; la cellule 9 y déclare `Formes`, les cellules 11/13/15 y déclarent chacune `resultat` — le noyau `.net-csharp` tolère la redéclaration d'un même nom de premier niveau d'une cellule à l'autre, mesuré sur le jumeau C# livré `GameTheory-02-NormalForm-CSharp.ipynb`, qui déclare `var sb` en tête de sept cellules).

## Acceptation

- Rejouer les MÊMES entrées que la source et retrouver les MÊMES valeurs : chaque quantité affichée est CALCULÉE et AFFICHÉE par la cellule du jumeau, jamais comparée en dur à une valeur du jumeau Python. Aucun échafaudage de parité dans le carnet (CoursIA#31679) : pas d'assertion contre une sortie du jumeau, pas de renvoi à un numéro de cellule de la source, pas de `throw` de contrôle qui empêcherait l'apprenant de changer un paramètre. La parité vit HORS du carnet — attestation `scripts/notebook_tools/twin_pairs.d/` et garde `twin-parity-changed`.
- ALÉA (mesuré) : aucun appel de générateur aléatoire dans la source ; aucun tirage dans le jumeau.
- Figures (mesuré) : la source ne trace aucune figure — **la règle d'échelle en nombre et la règle des quatre limites sont sans objet**, et le jumeau n'ajoute aucune figure. Le pendant de la règle « la figure imprime toutes ses valeurs » est ici **le tableau de la cellule 16** : il est repris tel quel (plus une ligne), il ne mesure rien et n'est pas une figure.
- Fratrie (mesuré) : le dossier `SciencesCalcul/Mathematiques/Analyse/` compte **9 carnets `-CSharp`** (ANALYSE-02b, 04, 06, 08, 09, 10, 12, 14b, 14d) et **aucun** pour ANALYSE-14 (mesuré) ; les conventions viennent des jumeaux C# du même dossier, en particulier `ANALYSE-14d-Chronologie-Navier-Stokes-CSharp.ipynb` (page sœur, même dossier, même capstone).
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucun Lean, aucune lecture de fichier, aucune écriture de fichier, aucun aléa, aucune mesure du temps, aucune figure. Les racines d'import de la source : **aucune** (mesuré) — ce portage est une **accretion from scratch**.
- **Les formes imprimées (le cœur de la page)** : `['etabli', 'non-claim']`, `['arbitrage', 'enonce', 'portee']`, `{'processus_termine': True, 'empreinte_concorde': True, 'confinement_verifie': False, 'aucun_orphelin': True}`, `True` / `False` — les quatre par des **fonctions nommées** de la classe `Formes` (`ListeDeChaines`, `DictionnaireFeuilles`, `Booleen`), **jamais** par l'interpolation implicite d'un type composite, jamais par le `ToString()` d'un `Dictionary` ou d'un tuple.
- **Le tri est calculé** : `LABELS` et `ECARTS` sont triés par `Array.Sort(…, StringComparer.Ordinal)` — le tri ordinal de .NET et le tri de Python coïncident sur des chaînes ASCII (`'e' < 'n'`, `'a' < 'e' < 'p'`). La liste rendue ne peut donc pas diverger de `sorted(...)`.
- **Aucune constante recopiée d'une sortie Python** : les seules constantes du carnet sont celles **citées** par la source — les six énoncés, les trois raisonnements, les quatre feuilles, les deux énumérations, le texte de l'exemple guidé. Les sorties dérivées (`['etabli', 'non-claim']`, `['arbitrage', 'enonce', 'portee']`, le `repr` du dictionnaire) sont **calculées** (tri + rendu), jamais recopiées.
- **Seconde route pour la valeur affichée** (écrite en clair dans la cellule de démonstration, sous la forme `// Exige : …`) : *cellule 9* — le verdict rendu est comparé à l'énumération des deux verdicts, par **deux routes du jumeau** (l'énumération déclarée et le verdict rendu) ; la garde est un invariant interne, elle ne compare jamais le jumeau à une sortie Python, et la cellule 9 **n'a aucun paramètre d'apprenant** — elle ne peut donc empêcher l'apprenant de changer quoi que ce soit. *Cellules 11, 13 et 15* — **aucun contrôle** : leur seul paramètre est `resultat`, que l'apprenant remplit ; une garde y empêcherait l'exercice même.
- Exercices : squelette compilable, `// TODO etudiant`, sans solution ni indice AJOUTÉ ; consignes et indices de la source conservés, réécrits en objets C# (exceptions 4, 5, 6). Les cellules 11, 13 et 15 exposent `resultat` — **nommé comme la source**. Un stub **sans résultat** rend `null` — jamais `0` : `resultat` est un type **référence** nullable (`(int numero, string valeur)[]?`, `(string lettre, string ecart)[]?`) et `rederiver` rend `bool?` à `null`. Les **lignes imprimées** restent celles de la source, mot pour mot (deux lignes par cellule d'exercice).
- **Commentaires de stub — réécrits en objets C#** : `resultat = None  # TODO etudiant : resultat = sorted(reponses.items())` → `// TODO etudiant : remplacer null par la liste triee des six couples (numero, valeur).` (cellule 11) ; `resultat = None  # TODO etudiant : resultat = sorted(ecarts.items())` → `// TODO etudiant : remplacer null par la liste triee des trois couples (lettre, ecart).` (cellule 13) ; la docstring de `rederiver` (cellule 15) devient un commentaire `///` et son `return None  # TODO etudiant` devient `=> null;` précédé de `// TODO etudiant : remplacer le corps par la conjonction des feuilles.` — **aucun littéral Python** (`None`, `sorted(`, `range(`, `dict(`, `values.values()`, `lambda`) ne subsiste dans un commentaire C#.
- **Identifiants** : ceux de la source qui sont des identifiants C# valides sont **conservés** — `enonce_temoin`, `verdict_temoin`, `enonces`, `LABELS`, `ECARTS`, `raisonnements`, `rapport_jouet`, `rederiver` (un paramètre, arité minimale), `resultat`, `verdict`. `None` devient `null` ; `synthese` et `feuilles` deviennent les **composants nommés** du tuple `rapport_jouet` ; le dictionnaire `feuilles` devient le tableau de tuples `(string nom, bool valeur)[]`.
- Structure : **19 cellules**, mêmes indices et mêmes types que la source (le portage ne peut ni ajouter ni retirer de cellule, scellé par twin-parity) ; les `using`, les deux affectations de culture et la classe `Formes` s'écrivent dans la **première cellule de code** (cellule 9), avant leur premier usage, **sans produire de sortie propre**. Chaque nom de haut niveau est déclaré **UNE fois** (`Formes` en cellule 9 ; `VERDICTS` en cellule 9 ; `enonces`/`LABELS` en cellule 11 ; `raisonnements`/`ECARTS` en cellule 13 ; `rapport_jouet`/`rederiver` en cellule 15).
- Avertissements nullable : aucune sortie ne porte `CS8632` ; les cellules 11, 13 et 15 commencent par `#nullable enable` (elles annotent un type référence avec `?`) ; la cellule 9 n'en a pas besoin (aucune annotation `?`).
- Culture (mesuré sur le siège ai-01 le 01/01) : la première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque formatage passe `CultureInfo.InvariantCulture` explicitement (dans `Formes.ListeDEntiers`) ; la cellule qui utilise `CultureInfo` porte `using System.Globalization;`.
- Fins de ligne : le noyau `.net-csharp` écrit `\r\n` (mesuré), comme tous les jumeaux C# déjà livrés sur `origin/main` ; la garde `check_rust_conformance.py` normalise `\r\n` → `\n` et `strip` (ligne 153). Le jumeau ne doit surtout pas convertir les sorties en `\n` à la main.
- Liens entrants (mesurés sur `origin/main`, HEAD `16f908959`) : (1) **barre de navigation du carnet Python source** — le lien de jumeau de cette page est dans la **cellule 2** (markdown), en fin de ligne : `**Navigation vers les accrétions** : … | [jumeau Rust](ANALYSE-14-Euler-Navier-Stokes-Rust.ipynb)` ; à la suite, sur **la même ligne**, ajouter ` | [jumeau C#](ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb)` — la casse suit le lien voisin (`[jumeau Rust]`, mesuré) ; (2) **barre du jumeau C# lui-même** (cellule 0, markdown) : **la forme mesurée sur le jumeau Rust de CETTE page** — une seule ligne de navigation, `**Navigation** : [Sommaire de la série](../../../SymbolicAI/Lean/README.md) · [Sous-série ANALYSE](README.md) · Python — source du portage : [ANALYSE-14-Euler-Navier-Stokes-Python.ipynb](ANALYSE-14-Euler-Navier-Stokes-Python.ipynb) · Issue [#15400](https://github.com/jsboige/CoursIA/issues/15400) · Issue [#16569](https://github.com/jsboige/CoursIA/issues/16569)` ; (3) **le jumeau Rust n'est pas dans le périmètre** du portage : on n'y touche pas (sa cellule 2 ne porte déjà plus de lien de jumeau) ; (4) **`README.md` du dossier** `SciencesCalcul/Mathematiques/Analyse/` : la **ligne 34** (mesurée) `| 14 | [ANALYSE-14-Euler-Navier-Stokes-Python](ANALYSE-14-Euler-Navier-Stokes-Python.ipynb) · [jumeau Rust](ANALYSE-14-Euler-Navier-Stokes-Rust.ipynb) (25 min) | …` gagne ` · [jumeau C#](ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb)` **à la suite du lien du jumeau Rust**, dans la même phrase — un lien seul, aucune autre ligne ajoutée ni déplacée.
- Fiche de paire (schéma des entrées, #34219) : l'entrée **existe déjà** — `scripts/notebook_tools/twin_pairs.d/analyse-14-euler-navier-stokes.yaml`, nom `ANALYSE-14-Euler-Navier-Stokes` (paire Python + Rust du 30/12) ; le portage C# la fait passer en **TRIPLET** : ajouter la clé `csharp: MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb` et l'entrée `engines.csharp: {engine: "bibliotheque standard .NET seule", entry: "implementation ecrite dans le carnet (aucun moteur externe)"}` ; `parity_level: semantic` (inchangé), `bridge_verdict: SOTA-OK` (la paire est *solver-free by design* des deux côtés), `implementation_independence: independent-rewrite` (inchangé) ; `known_differences` nomme les écarts d'idiomes : **listes et dictionnaires rendus par des fonctions nommées** (`Formes.ListeDeChaines`, `Formes.DictionnaireFeuilles`) au lieu du `repr` de Python, **booléens `True`/`False`** rendus par `Formes.Booleen`, **dictionnaire Python reconstruit** à partir d'un tableau de tuples nommés, **énumérations triées par `Array.Sort` + `StringComparer.Ordinal`**, et **stubs `null`** (Python `None`) au lieu d'un objet sentinelle. La fiche **Rust twin registry** n'est pas concernée (c'est une règle de la voie rapide des pages Rust ; une série C# n'exige que la fiche de paire et l'attestation que la livraison écrit).
- Tolérances : **aucune** — toutes les valeurs imprimées par cette page sont **exactes** (des chaînes, des listes triées et des booléens ; pas de flottant, pas d'entier calculé). Aucune comparaison approchée.
- La comparaison est EXÉCUTÉE et ses données sont NON VIDES : une cellule de code dont la sortie dit « non mesuré », « non attesté », « non recalculé » ou « aucune comparaison exécutée » est un rejet, sans exception. Exécution intégrale `.net-csharp`, zéro erreur, `git diff --check` propre, aucun avertissement nullable introduit ; `CATALOG-STATUS` conservé. Le grain est clos sur une PR vérifiée, pas sur une tentative.

Dépendances mesurées : **aucune** (la source n'importe rien ; la page est de la prose et des tris de chaînes).

---

*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source (blob `94046f9694bfaface111dc7a920366a255a957f8`, introduit par le commit `086380f640c64dea9b53ad19cc90f8d42f241dc9` ; arbre de ce commit `31e722e1017909f1ab6daa7210540e55d45ea242` ; arbre `origin/main` = `85ba67f8dda918cf81beff1aa37b4fa8c2b28905` au moment de la relecture, HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents C# a affiner par le producteur.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
