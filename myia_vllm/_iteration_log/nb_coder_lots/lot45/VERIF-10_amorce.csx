using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;
Console.OutputEncoding = Encoding.UTF8;

static void Print(FormattableString texte)
{
    Console.WriteLine(texte.ToString(CultureInfo.InvariantCulture));
}

// --- cellule 3 ---
const string ALEPH_0 = "ℵ₀";
const string ALEPH_1 = "ℵ₁";
const string ALEPH_2 = "ℵ₂";

static bool cardinale_est_refutee(string spectre, string continu)
{
    return !(spectre == ALEPH_0 || spectre == continu);
}

static bool parfaite_est_refutee(string spectre, bool contient_ensemble_parfait)
{
    return !(spectre == ALEPH_0 || contient_ensemble_parfait);
}

string spectre = ALEPH_1;
bool contient_parfait = false;
Print($"Exemple : spectre = {spectre}, ensemble parfait = {contient_parfait}");
Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "{0,-24} | {1,-25} | formulation parfaite", "hypothese sur le continu", "formulation cardinale"));
Console.WriteLine(new string('-', 82));
var regimes = new[]
{
    (nom: "CH  : 2^ℵ₀ = ℵ₁", continu: ALEPH_1),
    (nom: "¬CH : 2^ℵ₀ = ℵ₂", continu: ALEPH_2)
};
string[] spectres = { ALEPH_0, ALEPH_1, ALEPH_2 };
// Exige : sur les trois spectres de la page et dans chaque régime, un contre-exemple qui réfute cardinalement réfute aussi par la formulation parfaite dès qu'il n'a pas d'ensemble parfait ; un ensemble parfait présent, ou un spectre dénombrable, ne réfute jamais ; l'exemple affiché, de spectre non dénombrable, réfute cardinalement autant de régimes que de continus différents de son spectre.
bool proprietes = spectres.All(s => regimes.All(r => !cardinale_est_refutee(s, r.continu) || parfaite_est_refutee(s, false)))
    && spectres.All(s => !parfaite_est_refutee(s, true))
    && regimes.All(r => !cardinale_est_refutee(ALEPH_0, r.continu))
    && spectre != ALEPH_0
    && regimes.Count(r => cardinale_est_refutee(spectre, r.continu)) == regimes.Count(r => r.continu != spectre);
if (!proprietes)
{
    throw new InvalidOperationException("Contrôle des deux formulations échoué");
}
foreach (var regime in regimes)
{
    string c = cardinale_est_refutee(spectre, regime.continu)
        ? "REFUTEE"
        : "non refutee par cet exemple";
    string p = parfaite_est_refutee(spectre, contient_parfait)
        ? "REFUTEE"
        : "non refutee par cet exemple";
    Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "{0,-24} | {1,-25} | {2}", regime.nom, c, p));
}

// --- cellule 6 ---
static HashSet<string> arbre_binaire_complet(int profondeur)
{
    var arbre = new HashSet<string>(StringComparer.Ordinal) { "" };
    var frontiere = new List<string> { "" };
    for (int niveau = 0; niveau < profondeur; niveau++)
    {
        var suivante = new List<string>();
        foreach (string mot in frontiere)
        {
            foreach (char bit in new[] { '0', '1' })
            {
                string fils = mot + bit;
                if (arbre.Add(fils))
                {
                    suivante.Add(fils);
                }
            }
        }
        frontiere = suivante;
    }
    return arbre;
}

static HashSet<string> arbre_peigne(int profondeur)
{
    var arbre = new HashSet<string>(StringComparer.Ordinal);
    for (int n = 0; n <= profondeur; n++)
    {
        arbre.Add(new string('0', n));
    }
    for (int n = 0; n < profondeur; n++)
    {
        arbre.Add(new string('0', n) + "1");
    }
    return arbre;
}

static int hauteur_parfaite_directe(HashSet<string> arbre, string prefixe = "")
{
    string gauche = prefixe + "0";
    string droite = prefixe + "1";
    if (!arbre.Contains(gauche) || !arbre.Contains(droite))
    {
        return 0;
    }
    return 1 + Math.Min(hauteur_parfaite_directe(arbre, gauche), hauteur_parfaite_directe(arbre, droite));
}

static int hauteur_parfaite(HashSet<string> arbre)
{
    var enfants = new Dictionary<string, HashSet<string>>(StringComparer.Ordinal);
    foreach (string mot in arbre)
    {
        if (mot.Length > 0)
        {
            string parent = mot[..^1];
            if (!enfants.TryGetValue(parent, out HashSet<string> suite))
            {
                suite = new HashSet<string>(StringComparer.Ordinal);
                enfants[parent] = suite;
            }
            suite.Add(mot);
        }
    }
    var hauteur = new Dictionary<string, int>(StringComparer.Ordinal);
    foreach (string mot in arbre.OrderByDescending(m => m.Length).ThenBy(m => m, StringComparer.Ordinal))
    {
        if (enfants.TryGetValue(mot, out HashSet<string> suite) && suite.Count == 2)
        {
            string[] branches = suite.OrderBy(m => m, StringComparer.Ordinal).ToArray();
            hauteur[mot] = 1 + Math.Min(hauteur.GetValueOrDefault(branches[0]), hauteur.GetValueOrDefault(branches[1]));
        }
        else
        {
            hauteur[mot] = 0;
        }
    }
    return hauteur.GetValueOrDefault("");
}

var exemples = new[]
{
    (nom: "binaire complet, profondeur 3", profondeur: 3, arbre: arbre_binaire_complet(3)),
    (nom: "peigne, profondeur 7", profondeur: 7, arbre: arbre_peigne(7)),
    (nom: "peigne, profondeur 15", profondeur: 15, arbre: arbre_peigne(15))
};
int profondeurComplete = exemples[0].profondeur;
Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "{0,-32} | {1,6} | {2,16}", "arbre", "noeuds", "hauteur parfaite"));
Console.WriteLine(new string('-', 62));
bool treeRoute = exemples[0].arbre.Count == Enumerable.Range(0, profondeurComplete + 1).Sum(level => 1 << level)
    && exemples[0].arbre.Count(m => m.Length == profondeurComplete) == (1 << profondeurComplete)
    && exemples[1].arbre.Count == 2 * exemples[1].profondeur + 1
    && exemples[2].arbre.Count == 2 * exemples[2].profondeur + 1;
// Exige : le nombre de mots d'un arbre complet est la somme des niveaux ; le peigne a une branche et une feuille latérale par niveau, avec hauteur parfaite un.
if (!(treeRoute && exemples.All(e => hauteur_parfaite(e.arbre) == hauteur_parfaite_directe(e.arbre))))
{
    throw new InvalidOperationException("Contrôle des arbres binaires échoué");
}
foreach (var exemple in exemples)
{
    Console.WriteLine(string.Format(CultureInfo.InvariantCulture, "{0,-32} | {1,6} | {2,16}", exemple.nom, exemple.arbre.Count, hauteur_parfaite(exemple.arbre)));
}

// --- cellule 9 ---
const string DECLARATION =
    "ChatGPT 6.3 Astra came up with a counterexample to Martin's model-theoretic conjecture on " +
    "December 11th. On December 13th, ChatGPT showed that a counterexample to infinitary Vaught's " +
    "conjecture could be transferred to a counterexample to Vaught's conjecture for first-order " +
    "theories. This involved a variety of conversations by various of the authors with ChatGPT " +
    "about various topics but the ideas were primarily generated by ChatGPT. Perhaps our most " +
    "significant involvement was to tell ChatGPT that Martin's conjecture showed that certain " +
    "infinitary behaviour could be simulated in first-order logic, and that perhaps one could use " +
    "this to transfer the counterexample to first-order logic. We also suggested that the " +
    "counterexample to infinitary Vaught's conjecture (and indeed any infinitary sentence, after " +
    "Morleyization) consists of sentences of the form $\\forall \\bar{x} \\bigdoublevee \\varphi$ " +
    "and $\\forall \\bar{x} \\exists \\bar{y} \\varphi$ where $\\varphi$ stands for a " +
    "quantifier-free formula, and that the sentences of the first kind were the kind of sentences " +
    "that the counterexample to Martin's conjecture simulated in finitary first-order logic, " +
    "while sentences of the second kind are already finitary first-order. This writeup was " +
    "produced by ChatGPT with only slight edits. ChatGPT was used to formalize the counterexample " +
    "to Vaught's conjecture in Lean, using Ackerman, Freer, and Knight's formalization of their " +
    "counterexample to infinitary Vaught's conjecture available at " +
    "https://github.com/cameronfreer/vaught-conjecture-counterexample/. Our Lean formalization is " +
    "available at https://github.com/MatthewHT/Vaughts-conjecture/.";
string[] MARQUEURS =
{
    "December 11th", "December 13th", "primarily generated by ChatGPT", "most significant involvement",
    "produced by ChatGPT with only slight edits", "cameronfreer/vaught-conjecture-counterexample", "MatthewHT/Vaughts-conjecture"
};
int[] positions = MARQUEURS.Select(m => DECLARATION.IndexOf(m, StringComparison.Ordinal)).ToArray();
int[] runePositions = MARQUEURS.Select(m =>
{
    int offset = DECLARATION.IndexOf(m, StringComparison.Ordinal);
    return offset < 0 ? -1 : DECLARATION[..offset].EnumerateRunes().Count();
}).ToArray();
string page_html = DECLARATION.Replace("our most significant involvement", "our most  ignificant involvement", StringComparison.Ordinal);
var ecarts = DECLARATION.EnumerateRunes().Zip(page_html.EnumerateRunes())
    .Select((pair, index) => (pair, index))
    .Where(item => item.pair.First != item.pair.Second)
    .Select(item => (item.index, pdf: item.pair.First.ToString(), page: item.pair.Second.ToString()))
    .ToList();
string phrasePdf = "our most significant involvement";
string phrasePage = "our most  ignificant involvement";
int debutPdf = DECLARATION.IndexOf(phrasePdf, StringComparison.Ordinal);
int debutPage = page_html.IndexOf(phrasePage, StringComparison.Ordinal);
// Exige : positions et longueur se recomptent en points de code Unicode (texte ASCII pur : les deux indexations coïncident) ; hors de la phrase remplacée, déclaration et page HTML sont identiques ; chaque écart rapporté tombe dans la phrase, sur un caractère qui diffère.
bool horsPhraseIdentique = debutPdf >= 0 && debutPage == debutPdf
    && string.Equals(DECLARATION[..debutPdf], page_html[..debutPage], StringComparison.Ordinal)
    && string.Equals(DECLARATION[(debutPdf + phrasePdf.Length)..], page_html[(debutPage + phrasePage.Length)..], StringComparison.Ordinal);
bool ecartsDansLaPhrase = phrasePdf.Length == phrasePage.Length
    && ecarts.All(e => e.index >= debutPdf && e.index < debutPdf + phrasePdf.Length
                       && phrasePdf[e.index - debutPdf] == e.pdf[0] && phrasePage[e.index - debutPdf] == e.page[0]);
if (!(positions.All(p => p >= 0) && positions.SequenceEqual(runePositions) && positions[0] < positions[1]
      && DECLARATION.EnumerateRunes().Count() == DECLARATION.Length && horsPhraseIdentique && ecartsDansLaPhrase))
{
    throw new InvalidOperationException("Contrôle textuel de provenance échoué");
}
for (int index = 0; index < MARQUEURS.Length; index++)
{
    Print($"position {positions[index],5} : {MARQUEURS[index]}");
}
Print($"longueur de la declaration citee : {DECLARATION.EnumerateRunes().Count()} caracteres");
Print($"ecarts PDF -> page HTML : {ecarts.Count}");
foreach (var ecart in ecarts)
{
    Print($"  position {ecart.index} : PDF '{ecart.pdf}' contre page HTML '{ecart.page}'");
}

// --- cellule 12 ---
static string fmt_entrees(int? valeur)
{
    return valeur is null ? "non relevé" : valeur.Value.ToString(CultureInfo.InvariantCulture);
}

var MESURES = new[]
{
    (depot: "cameronfreer/vaught-conjecture-counterexample", lean_dossier: 891, entrees_dossier: (int?)972, etoiles_dossier: 2, lean_re_mesure: 903, entrees_re_mesure: 982, etoiles_re_mesure: 3, head: "f5e0bb9d", pousse_utc: "2026-12-14T17:12:58Z", toolchain: "v4.36.0-rc1", licence: "Apache-2.0 (LICENSE a la racine)"),
    (depot: "MatthewHT/Vaughts-conjecture", lean_dossier: 229, entrees_dossier: (int?)null, etoiles_dossier: 0, lean_re_mesure: 229, entrees_re_mesure: 266, etoiles_re_mesure: 3, head: "b8573d41", pousse_utc: "2026-12-14T03:25:36Z", toolchain: "4.36.0", licence: "GitHub: null ; lean/README.md: Apache-2.0 code seul")
};
int total_lean_dossier = MESURES.Sum(m => m.lean_dossier);
int total_lean_re_mesure = MESURES.Sum(m => m.lean_re_mesure);
// Exige : l'écart entre les deux totaux est la somme des écarts par dépôt ; la colonne des entrées d'arbre du dossier garde des valeurs toutes distinctes, dont la valeur absente (une valeur absente reste distincte d'un entier).
int sommeDesEcarts = 0;
foreach (var mesure in MESURES)
{
    sommeDesEcarts += mesure.lean_re_mesure - mesure.lean_dossier;
}
string[] entreesDossier = MESURES.Select(m => fmt_entrees(m.entrees_dossier)).ToArray();
if (!((total_lean_re_mesure - total_lean_dossier) == sommeDesEcarts
      && entreesDossier.Distinct().Count() == entreesDossier.Length
      && Array.Exists(entreesDossier, t => t == fmt_entrees(null))))
{
    throw new InvalidOperationException("Contrôle des mesures de dépôts échoué");
}
foreach (var m in MESURES)
{
    Console.WriteLine(m.depot);
    Print($"  relevé du dossier : {m.lean_dossier} fichiers .lean, {fmt_entrees(m.entrees_dossier)} entrées d'arbre, {m.etoiles_dossier} étoiles");
    Print($"  re-mesuré 14/12   : {m.lean_re_mesure} fichiers .lean, {m.entrees_re_mesure} entrées d'arbre, {m.etoiles_re_mesure} étoiles");
    Print($"  tête {m.head} poussée {m.pousse_utc} ; Lean {m.toolchain}");
    Print($"  licence : {m.licence}");
}
Print($"total des fichiers .lean : dossier = {total_lean_dossier}, re-mesure = {total_lean_re_mesure}");

// --- cellule 20 ---
#nullable enable
// TODO etudiant : compléter `verdicts` avec des scénarios et les deux méthodes ci-dessus.
static List<(string spectre, string continu, bool contient_parfait, bool cardinale_refutee, bool parfaite_refutee)>? verdicts(IEnumerable<(string spectre, string continu, bool contient_parfait)> scenarios)
{
    // TODO etudiant
    return null;
}
var scenarios = new[]
{
    (spectre: "ℵ₀", continu: "ℵ₁", contient_parfait: false),
    (spectre: "ℵ₁", continu: "ℵ₁", contient_parfait: false),
    (spectre: "ℵ₁", continu: "ℵ₂", contient_parfait: false),
    (spectre: "ℵ₂", continu: "ℵ₂", contient_parfait: true)
};
List<(string spectre, string continu, bool contient_parfait, bool cardinale_refutee, bool parfaite_refutee)>? resultatExercice1 = verdicts(scenarios);
if (resultatExercice1 is null)
{
    Console.WriteLine("Exercice a completer");
}

// --- cellule 22 ---
#nullable enable
// TODO etudiant : écrire la fonction récursive qui teste la présence d'un sous-arbre complet.
static bool? contient_sous_arbre_parfait(HashSet<string> arbre, int hauteur)
{
    // TODO etudiant
    return null;
}
bool? resultatExercice2 = contient_sous_arbre_parfait(arbre_binaire_complet(3), 3);
if (resultatExercice2 is null)
{
    Console.WriteLine("Exercice a completer");
}

// --- cellule 24 ---
#nullable enable
// TODO etudiant : qualifier les maillons et ajouter une raison courte pour chacun.
string[] maillons = { "preprint_afk", "depot_lean_afk", "note_hexagon", "depot_lean_mht", "annuaire_olp", "theoreme_morley" };
// TODO etudiant
Dictionary<string, (string qualification, string raison)>? statuts = null;
if (statuts is null || statuts.Count == 0)
{
    Console.WriteLine("Exercice a completer");
}
