#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;
Console.OutputEncoding = Encoding.UTF8;

const int LIMIT = 6;
const string VUE_EXACTE = "exact";
const string VUE_SIGNE = "sign";
const string VUE_MAGNITUDE = "magnitude";
const string ETABLI = "etabli";
const string REFUTE = "refute";
const string INDETERMINE = "indetermine";
const string INCOHERENT = "incoherent";
const string IDENTIFIE = "identifie";
const string NON_IDENTIFIE = "non_identifie";

static Dictionary<string, Func<int, int>> VUES() => new()
{
    [VUE_EXACTE] = x => x,
    [VUE_SIGNE] = x => Math.Sign(x),
    [VUE_MAGNITUDE] = x => Math.Abs(x)
};

static int Vue(string vue, int x)
{
    return VUES()[vue](x);
}

static int taille_univers()
{
    return (2 * LIMIT + 1) * (2 * LIMIT + 1);
}

static List<(int latent, int bruit)> temoins_de_zero(List<(int latent, int bruit)> couples)
{
    return couples.Where(couple => couple.latent == 0).ToList();
}

static List<(int latent, int bruit)> candidats(int residual, int borne, string vue, bool zeroSuppose = false)
{
    var result = new List<(int latent, int bruit)>();
    int observation = Vue(vue, residual);

    for (int latent = -LIMIT; latent <= LIMIT; latent++)
    {
        if (zeroSuppose && latent != 0)
        {
            continue;
        }

        for (int bruit = -LIMIT; bruit <= LIMIT; bruit++)
        {
            if (Math.Abs(bruit) <= borne && Vue(vue, latent + bruit) == observation)
            {
                result.Add((latent, bruit));
            }
        }
    }

    return result;
}

static string verdict_presence(List<(int latent, int bruit)> couples)
{
    if (couples.Count == 0)
    {
        return INCOHERENT;
    }

    if (couples.All(couple => couple.latent != 0))
    {
        return ETABLI;
    }

    if (couples.All(couple => couple.latent == 0))
    {
        return REFUTE;
    }

    return INDETERMINE;
}

static (string verdict, List<int> valeurs) verdict_identification(List<(int latent, int bruit)> couples)
{
    var valeurs = couples.Select(couple => couple.latent).Distinct().OrderBy(latent => latent).ToList();

    if (couples.Count == 0)
    {
        return (INCOHERENT, valeurs);
    }

    if (valeurs.Count == 1)
    {
        return (IDENTIFIE, valeurs);
    }

    return (NON_IDENTIFIE, valeurs);
}

static (List<(int latent, int bruit)> couples, string presence, string identification, List<int> valeurs) evaluer(
    int residual,
    int borne,
    string vue,
    bool zeroSuppose)
{
    var couples = candidats(residual, borne, vue, zeroSuppose);
    var identification = verdict_identification(couples);
    return (couples, verdict_presence(couples), identification.verdict, identification.valeurs);
}

static int VueOracle(string vue, int total)
{
    if (vue == "exact")
    {
        return total;
    }

    if (vue == "sign")
    {
        return total < 0 ? -1 : total > 0 ? 1 : 0;
    }

    if (vue == "magnitude")
    {
        return Math.Abs(total);
    }

    throw new ArgumentException("vue inconnue");
}

static (HashSet<(int latent, int bruit)> couples, string presence, string identification, List<int> valeurs) oracle_independant(
    int residual,
    int borne,
    string vue,
    bool zeroSuppose)
{
    var couples = new HashSet<(int latent, int bruit)>();
    int observation = VueOracle(vue, residual);
    int latentStart = zeroSuppose ? 0 : -LIMIT;
    int latentEnd = zeroSuppose ? 0 : LIMIT;

    for (int latent = latentStart; latent <= latentEnd; latent++)
    {
        for (int bruit = -LIMIT; bruit <= LIMIT; bruit++)
        {
            if (Math.Abs(bruit) <= borne && VueOracle(vue, latent + bruit) == observation)
            {
                couples.Add((latent, bruit));
            }
        }
    }

    if (couples.Count == 0)
    {
        return (couples, INCOHERENT, INCOHERENT, new List<int>());
    }

    var flags = couples.Select(couple => couple.latent != 0).Distinct().ToHashSet();
    string presence = flags.SetEquals(new[] { true })
        ? ETABLI
        : flags.SetEquals(new[] { false })
            ? REFUTE
            : INDETERMINE;
    var valeurs = couples.Select(couple => couple.latent).Distinct().OrderBy(latent => latent).ToList();
    string identification = valeurs.Count == 1 ? IDENTIFIE : NON_IDENTIFIE;
    return (couples, presence, identification, valeurs);
}

// Cellule 3 — espace fini, vues et candidats.
// Exige : l'univers compté directement égale la somme des candidats possibles sur le domaine complet.
int universDirect = 0;
for (int latent = -LIMIT; latent <= LIMIT; latent++)
{
    for (int bruit = -LIMIT; bruit <= LIMIT; bruit++)
    {
        universDirect++;
    }
}
int universFormule = taille_univers();
if (universDirect != universFormule)
{
    throw new InvalidOperationException("univers incoherent");
}
Console.WriteLine($"Univers fini : {universFormule.ToString(CultureInfo.InvariantCulture)} couples (latent, bruit)");
int totalExemple = 2 + (-1);
Console.WriteLine($"Vue exacte du couple (2, -1) : {Vue(VUE_EXACTE, totalExemple).ToString(CultureInfo.InvariantCulture)}");
Console.WriteLine($"Vue de signe du couple (2, -1) : {Vue(VUE_SIGNE, totalExemple).ToString(CultureInfo.InvariantCulture)}");

// Cellule 6 — verdicts sur les candidats.
// Exige : l'ensemble trié des latentes distinctes confirme les trois verdicts d'identification.
foreach (int borne in new[] { 1, 2 })
{
    var couples = candidats(2, borne, VUE_EXACTE);
    var identification = verdict_identification(couples);
    string candidatsTexte = string.Join(", ", couples);
    string valeursTexte = string.Join(", ", identification.valeurs);
    var latentes = new SortedSet<int>(couples.Select(couple => couple.latent));
    bool routesConcordent = latentes.SetEquals(identification.valeurs)
        && (identification.verdict == IDENTIFIE) == (latentes.Count == 1)
        && (identification.verdict == NON_IDENTIFIE) == (latentes.Count > 1);
    if (!routesConcordent)
    {
        throw new InvalidOperationException("verdict d'identification incoherent");
    }
    Console.WriteLine($"borne={borne} candidats={candidatsTexte} presence={verdict_presence(couples)} identification={identification.verdict} valeurs={valeursTexte}");
}
var incoherent = candidats(2, 0, VUE_EXACTE, true);
Console.WriteLine("cas incoherent : " + verdict_presence(incoherent));

// Cellule 9 — cas discriminants et révision.
// Exige : apres.couples est inclus dans avant.couples, et le nombre éliminé égale leur différence de tailles.
var CAS_SIMPLES = new List<(string etiquette, int residual, int borne, string vue, bool zeroSuppose)>
{
    ("2,1,exact,faux", 2, 1, VUE_EXACTE, false),
    ("2,2,exact,faux", 2, 2, VUE_EXACTE, false),
    ("0,0,exact,faux", 0, 0, VUE_EXACTE, false),
    ("2,0,magnitude,faux", 2, 0, VUE_MAGNITUDE, false),
    ("2,2,exact,vrai", 2, 2, VUE_EXACTE, true)
};
foreach (var cas in CAS_SIMPLES)
{
    var resultat = evaluer(cas.residual, cas.borne, cas.vue, cas.zeroSuppose);
    string valeursTexte = string.Join(", ", resultat.valeurs);
    Console.WriteLine($"{cas.etiquette,-22} candidats={string.Join(", ", resultat.couples)} presence={resultat.presence} identification={resultat.identification} valeurs={valeursTexte}");
}
var avant = evaluer(2, 2, VUE_EXACTE, false);
var apres = evaluer(2, 1, VUE_EXACTE, false);
var elimines = avant.couples.Except(apres.couples).OrderBy(couple => couple.latent).ThenBy(couple => couple.bruit).ToList();
bool revisionConcorde = apres.couples.All(couple => avant.couples.Contains(couple))
    && elimines.Count == avant.couples.Count - apres.couples.Count;
if (!revisionConcorde)
{
    throw new InvalidOperationException("revision incoherente");
}
var valeursApresTexte = string.Join(", ", apres.valeurs);
Console.WriteLine($"revision 2,2->2,1        elimines={string.Join(", ", elimines)} presence={avant.presence}->{apres.presence} identification={avant.identification}->{apres.identification} valeurs={valeursApresTexte}");

// Cellule 11 — oracle indépendant par parcours cartésien et ensemble.
// Exige : les ensembles et les deux verdicts du modèle et de l'oracle sont égaux pour chaque configuration.
int nb_cas = 0;
int nbAccords = 0;
for (int residual = -LIMIT; residual <= LIMIT; residual++)
{
    foreach (string vue in new[] { VUE_EXACTE, VUE_MAGNITUDE, VUE_SIGNE })
    {
        for (int borne = 0; borne <= LIMIT; borne++)
        {
            foreach (bool zeroSuppose in new[] { false, true })
            {
                nb_cas++;
                var modele = evaluer(residual, borne, vue, zeroSuppose);
                var oracle = oracle_independant(residual, borne, vue, zeroSuppose);
                bool accords = modele.couples.ToHashSet().SetEquals(oracle.couples)
                    && modele.presence == oracle.presence
                    && modele.identification == oracle.identification
                    && modele.valeurs.SequenceEqual(oracle.valeurs);
                if (accords)
                {
                    nbAccords++;
                }
            }
        }
    }
}
Console.WriteLine($"confrontation modele / oracle independant : {nbAccords}/{nb_cas} configurations d'accord");

// Cellule 14 — exercice 1.
#nullable enable
static string? verdict_presence_etudiant(List<(int latent, int bruit)> couples)
{
    // TODO etudiant
    return null;
}
Console.WriteLine("Exercice 1 - etat courant du verdict de presence :");
foreach (var cas in CAS_SIMPLES)
{
    var couples = candidats(cas.residual, cas.borne, cas.vue, cas.zeroSuppose);
    string? verdict = verdict_presence_etudiant(couples);
    string etat = verdict ?? "a completer";
    Console.WriteLine($"  {cas.etiquette,-22} verdict={etat} (attendu={verdict_presence(couples)})");
}

// Cellule 16 — contre-témoins.
// Exige : les couples de latente nulle filtrés directement sont exactement ceux qui empêchent l'universalité.
foreach (int borne in new[] { 1, 2 })
{
    var couples = candidats(2, borne, VUE_EXACTE);
    var temoins = temoins_de_zero(couples);
    bool presenceConcorde = temoins.Count == 0 ? verdict_presence(couples) == ETABLI : verdict_presence(couples) != ETABLI;
    if (!presenceConcorde)
    {
        throw new InvalidOperationException("contre-temoin incoherent");
    }
    Console.WriteLine($"residu=2 borne={borne} presence={verdict_presence(couples)} temoins de zero={string.Join(", ", temoins)}");
}
var couplesZero = candidats(2, 2, VUE_EXACTE, true);
var identificationZero = verdict_identification(couplesZero);
string valeursZeroTexte = string.Join(", ", identificationZero.valeurs);
Console.WriteLine($"residu=2 borne=2 zero_suppose=True candidats= {string.Join(", ", couplesZero)} presence= {verdict_presence(couplesZero)} identification={identificationZero.verdict}, valeurs={valeursZeroTexte}");

// Cellule 19 — exercice 2.
#nullable enable
static (string?, (int latent, int bruit)?)? verdict_presence_avec_temoin(
    int residual,
    int borne,
    string vue,
    bool zeroSuppose)
{
    // TODO etudiant
    return null;
}
Console.WriteLine("Exercice 2 - verdict de presence accompagne de son contre-temoin :");
foreach (var cas in new[]
{
    (etiquette: "2,2,exact,faux", residual: 2, borne: 2, vue: VUE_EXACTE),
    (etiquette: "2,1,exact,faux", residual: 2, borne: 1, vue: VUE_EXACTE),
    (etiquette: "2,2,sign,faux", residual: 2, borne: 2, vue: VUE_SIGNE)
})
{
    var resultat = verdict_presence_avec_temoin(cas.residual, cas.borne, cas.vue, false);
    string etat = resultat is null ? "a completer" : resultat.ToString() ?? "a completer";
    Console.WriteLine($"  {cas.etiquette,-22} {etat}");
}

// Cellule 21 — révision d'évidence et monotonie.
// Exige : les candidats retirés sont dans l'ensemble initial, et l'ensemble resserré est inclus dans l'initial.
var candidatsAvant = candidats(2, 2, VUE_EXACTE);
var candidatsApres = candidats(2, 1, VUE_EXACTE);
var retires = candidatsAvant.Except(candidatsApres).OrderBy(couple => couple.latent).ThenBy(couple => couple.bruit).ToList();
var temoinsRetires = retires.Where(couple => couple.latent == 0).ToList();
bool inclus = candidatsApres.All(couple => candidatsAvant.Contains(couple));
if (!inclus || retires.Any(couple => !candidatsAvant.Contains(couple)))
{
    throw new InvalidOperationException("revision non monotone");
}
Console.WriteLine("candidats avant (borne=2) : " + string.Join(", ", candidatsAvant));
Console.WriteLine("candidats apres (borne=1) : " + string.Join(", ", candidatsApres));
Console.WriteLine("elimines : " + string.Join(", ", retires) + " dont temoins de zero : " + string.Join(", ", temoinsRetires));
Console.WriteLine("presence : " + verdict_presence(candidatsAvant) + " -> " + verdict_presence(candidatsApres));
var identificationApres = verdict_identification(candidatsApres);
string valeursverdict_identificationApres = string.Join(", ", identificationApres.valeurs);
Console.WriteLine($"identification apres : {identificationApres.verdict}, valeurs={valeursverdict_identificationApres}");
int nbChaines = 0;
for (int residual = -LIMIT; residual <= LIMIT; residual++)
{
    foreach (string vue in new[] { VUE_EXACTE, VUE_MAGNITUDE, VUE_SIGNE })
    {
        foreach (bool zeroSuppose in new[] { false, true })
        {
            var precedent = candidats(residual, 0, vue, zeroSuppose).ToHashSet();
            for (int borne = 1; borne <= LIMIT; borne++)
            {
                var courant = candidats(residual, borne, vue, zeroSuppose).ToHashSet();
                if (!precedent.IsSubsetOf(courant))
                {
                    throw new InvalidOperationException("monotonie non satisfaite");
                }
                precedent = courant;
            }
            nbChaines++;
        }
    }
}
Console.WriteLine($"monotonie verifiee sur {nbChaines} chaines de bornes (emboitement croissant)");

// Cellule 24 — exercice 3.
#nullable enable
static Dictionary<string, object>? effet_resserrement(
    int residual,
    int borneAvant,
    int borneApres,
    string vue,
    bool zeroSuppose)
{
    // TODO etudiant
    return null;
}
var effet = effet_resserrement(2, 2, 1, VUE_EXACTE, false);
if (effet is null)
{
    Console.WriteLine("Exercice 3 - effet du resserrement (2,2)->(2,1) : a completer");
}
else
{
    Console.WriteLine("Exercice 3 - effet du resserrement (2,2)->(2,1) : " + effet);
}
