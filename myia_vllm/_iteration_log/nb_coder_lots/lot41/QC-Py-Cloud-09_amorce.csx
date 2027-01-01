// Amorce du spécifieur — QC-Py-Cloud-09-OptionWheel (jumeau C#, BCL seule).
// Chaque bloc « Cellule N » correspond à une cellule de code du carnet source
// MyIA.AI.Notebooks/QuantConnect/Python/QC-Py-Cloud-09-OptionWheel-Python.ipynb
// (cellules de code : 4, 7, 11, 14, 17, 20).
#nullable enable
using System.Globalization;
using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ---------------------------------------------------------------- formes named
// Forme Python d'un flottant signé à zéro décimal : `{:+7.0f}`.
static string FormeSigne(double valeur)
{
    return valeur.ToString("+0;-0;+0", CultureInfo.InvariantCulture);
}

// Forme Python d'un pourcentage à une décimale : `{:13.1%}`.
static string FormePourcentage(double valeur)
{
    return (valeur * 100.0).ToString("0.0", CultureInfo.InvariantCulture) + "%";
}

// Forme Python d'un entier aligné à droite : `{:10d}`.
static string FormeEntier(int valeur)
{
    return valeur.ToString(CultureInfo.InvariantCulture).PadLeft(10);
}

// Forme Python d'un texte aligné à droite : `{s:>N}`.
static string FormeTexteDroite(string texte, int largeur)
{
    return texte.PadLeft(largeur);
}

// ------------------------------------------------------- helpers de calcul
// `math.comb(n, k)` de Python vu comme flottant : l'entier EXACT en BigInteger,
// puis l'arrondi au plus proche de cet entier (comme `float(entier)`).
static BigInteger Comb(int n, int k)
{
    if (k < 0 || k > n) { return BigInteger.Zero; }
    int m = Math.Min(k, n - k);
    BigInteger r = BigInteger.One;
    for (int i = 1; i <= m; i++) { r = r * (n - m + i) / i; }
    return r;
}

// Somme de Neumaier : celle de `sum()` en Python 3.12 et suivants.
static double SommeCompensee(List<double> valeurs)
{
    double s = 0.0;
    double c = 0.0;
    foreach (double x in valeurs)
    {
        double t = s + x;
        if (Math.Abs(s) >= Math.Abs(x)) { c += (s - t) + x; } else { c += (x - t) + s; }
        s = t;
    }
    return (c != 0.0 && !double.IsInfinity(c)) ? s + c : s;
}

// ============================================================ Cellule 4
// La loi binomiale : probabilité d'un bilan positif après n opérations.
{
    double p = 0.15; // probabilité d'assignation

    Console.WriteLine($"{FormeTexteDroite("opérations", 10)} {FormeTexteDroite("bilan positif", 13)}");
    foreach (int n in new[] { 12, 52, 260, 520 })
    {
        List<double> termes = new List<double>();
        int nbTermes = 0;
        for (int k = 0; k <= n; k++)
        {
            if (200 * (n - k) - 1800 * k > 0)
            {
                termes.Add((double)Comb(n, k) * Math.Pow(p, k) * Math.Pow(1.0 - p, n - k));
                nbTermes++;
            }
        }
        double proba = SommeCompensee(termes);

        // Exige : le nombre de termes retenus est bien ceil(n / 10), compte par
        // l'inégalité des gains (200*(n-k) - 1800*k > 0 équivaut à k < n/10).
        int nbTermesAttendu = (n + 9) / 10;
        if (nbTermes != nbTermesAttendu)
        {
            throw new Exception($"Nombre de termes inattendu pour n = {n}.");
        }

        // Exige : la même probabilité, recalculée par la récurrence de la loi
        // binomiale (P(0) puis P(k+1) = P(k) * (n-k)/(k+1) * p/(1-p)), tombe
        // d'accord avec la somme directe à un trillionième près.
        List<double> termesRecurrence = new List<double>();
        double pk = Math.Pow(1.0 - p, n);
        for (int k = 0; k < nbTermesAttendu; k++)
        {
            termesRecurrence.Add(pk);
            pk = pk * (n - k) / (k + 1) * p / (1.0 - p);
        }
        double probaRecurrence = SommeCompensee(termesRecurrence);
        if (Math.Abs(proba - probaRecurrence) > 1e-12 * Math.Max(1.0, proba))
        {
            throw new Exception($"Les deux routes de la loi binomiale divergent pour n = {n}.");
        }

        Console.WriteLine($"{FormeEntier(n)} {FormeTexteDroite(FormePourcentage(proba), 13)}");
    }
}

// ============================================================ Cellule 7
// Exercice 1 : Calculer l'esperance de gain d'une vente de put
// TODO etudiant : implementer expected_value(p_assignment, premium, avg_loss) -> double
// Indice : E[G] = (1 - p_assignment) * premium - p_assignment * avg_loss
static double? expected_value(double p_assignment, double premium, double avg_loss)
{
    return null; // TODO etudiant : calculer l'esperance
}
// L'appel n'est pas imprimé : il n'existe aucune ligne de sortie de la source
// qui porte le résultat de la fonction.
_ = expected_value(0.15, 200.0, 1800.0);
Console.WriteLine("Exercice a completer");

// ============================================================ Cellule 11
// Le put est assigné à 95, le titre tombe à 70, puis remonte à 100.
{
    double prime_put = 2.0;
    double strike_put = 95.0;
    double creux = 70.0;
    double prime_call = 1.5;
    double final = 100.0;
    // Le call vendu au creux plafonne le prix de revente à 5 % au-dessus de 70.
    double strike_call = 1.05 * creux;

    // Gains par action : primes encaissées, moins le prix payé, plus le prix de revente.
    double roue = prime_put - strike_put + prime_call + Math.Min(final, strike_call);
    double sans_call = prime_put - strike_put + final;
    double detention = final - 100.0;

    // Exige : le plafond du call vaut aussi par une seconde route (creux + 5 % de creux),
    // et le prix de revente retenu est bien le plafond (le cours final est au-dessus).
    double strikeCallSecondeRoute = creux + 0.05 * creux;
    if (strike_call != strikeCallSecondeRoute)
    {
        throw new Exception("Les deux routes du strike du call divergent.");
    }
    if (Math.Min(final, strike_call) != strike_call)
    {
        throw new Exception("Le plafond du call ne devrait pas se déclencher ici.");
    }

    // Exige : le gain de la roue se recalcule par un regroupement différent des
    // mêmes termes (primes d'un côté, prix d'achat de l'autre).
    double roueSecondeRoute = (prime_put + prime_call) - (strike_put - Math.Min(final, strike_call));
    if (Math.Abs(roue - roueSecondeRoute) > 1e-12 * Math.Max(1.0, Math.Abs(roue)))
    {
        throw new Exception("Les deux routes du gain de la roue divergent.");
    }

    var lignes = new (string Nom, double Gain)[]
    {
        ("roue (put puis call)", roue),
        ("put assigné, sans call", sans_call),
        ("action gardée depuis 100 $", detention),
    };
    foreach (var (nom, gain) in lignes)
    {
        Console.WriteLine($"{nom.PadRight(26)} : {FormeSigne(100.0 * gain).PadLeft(7)} $ par contrat");
    }
}

// ============================================================ Cellule 14
// Exercice 2 : Identifier les scenarii de perte du wheel
// TODO etudiant : pour chaque scenario, decrire le mecanisme de perte + 1 mitigation
Dictionary<string, string?> loss_scenarios = new Dictionary<string, string?>
{
    ["crash_concurrent"] = null,    // TODO etudiant : description + mitigation
    ["action_devaluee"] = null,     // ex: action assignee qui continue de chuter
    ["volatilite_implose"] = null,  // IV crush apres un evenement
};
// Indice : la diversification et le position sizing sont les premieres mitigations
_ = loss_scenarios;
Console.WriteLine("Exercice a completer");

// ============================================================ Cellule 17
// Put seul : prime de 2 dollars, moins la perte si le cours finit sous le strike de 95.
double resultat_put_seul(double cours) => 100.0 * (2.0 - Math.Max(95.0 - cours, 0.0));
// Écart de puts : prime nette 2 - 0,60, moins la perte du put à 95,
// plus la récupération du put acheté à 85.
double resultat_ecart(double cours) => 100.0 * (2.0 - 0.6 - Math.Max(95.0 - cours, 0.0) + Math.Max(85.0 - cours, 0.0));
{
    Console.WriteLine($"{FormeTexteDroite("cours final", 11)} {FormeTexteDroite("put seul", 9)} {FormeTexteDroite("écart", 7)}");
    foreach (int cours in new[] { 105, 95, 90, 75, 60 })
    {
        // Exige : les deux résultats se recalculent par un regroupement différent
        // des mêmes termes (perte du put à 95 d'un côté, récupération du put à 85
        // de l'autre) : les deux routes doivent coïncider.
        double putSeulSecondeRoute = 100.0 * 2.0 - 100.0 * Math.Max(95.0 - cours, 0.0);
        double ecartSecondeRoute = 100.0 * (2.0 - 0.6) - 100.0 * Math.Max(95.0 - cours, 0.0) + 100.0 * Math.Max(85.0 - cours, 0.0);
        if (Math.Abs(resultat_put_seul(cours) - putSeulSecondeRoute) > 1e-9 * Math.Max(1.0, Math.Abs(putSeulSecondeRoute)))
        {
            throw new Exception($"Les deux routes du put seul divergent pour {cours}.");
        }
        if (Math.Abs(resultat_ecart(cours) - ecartSecondeRoute) > 1e-9 * Math.Max(1.0, Math.Abs(ecartSecondeRoute)))
        {
            throw new Exception($"Les deux routes de l'écart de puts divergent pour {cours}.");
        }

        Console.WriteLine($"{cours.ToString(CultureInfo.InvariantCulture).PadLeft(11)} {FormeSigne(resultat_put_seul(cours)).PadLeft(9)} {FormeSigne(resultat_ecart(cours)).PadLeft(7)}");
    }
}

// ============================================================ Cellule 20
// Exercice 3 : Concevoir un wheel defensif
// TODO etudiant : 3 modifications avec justification de l'impact risque
Dictionary<string, string?> defensive_modifications = new Dictionary<string, string?>
{
    ["diversification"] = null,  // TODO etudiant : ex: 20+ sous-jacents non correlates
    ["position_sizing"] = null,  // ex: max 1% capital par trade
    ["regime_filter"] = null,    // ex: desactiver si VIX > 30
};
// Indice : chaque modification reduit le revenu mais protege contre le risque de queue
_ = defensive_modifications;
Console.WriteLine("Exercice a completer");
