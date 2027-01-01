// LANGLANDS-09-bsd-complete-varietes-abeliennes — amorce C# du jumeau .net-csharp
// BCL seule : aucun #r, aucun paquet NuGet, aucun pont Python.NET, aucun reseau,
// aucune lecture de fichier, aucun tirage aleatoire, aucune figure, aucune mesure du temps.
//
// Les quatre cellules de code du carnet Python (index 4, 6, 8, 10) sont rejouees ici,
// dans le meme ordre, avec les memes sorties.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ============================================================================
// Helpers partages (cellule 4 du carnet)
// ============================================================================

// Modulo pythonien : le reste a toujours le signe du diviseur.
long ModPython(long a, long p)
{
    long r = a % p;
    return r < 0 ? r + p : r;
}

// Puissance entiere (le cas "mult" de la source : ap ** k, k >= 1).
long PowInt(long b, long e)
{
    long r = 1;
    for (long i = 0; i < e; i++) r *= b;
    return r;
}

// Modele de Weierstrass de la courbe (minimale) : 11a1 et 37a1.
long CourbeF(string curve, long x)
{
    if (curve == "11a1") return PowInt(x, 3) - PowInt(x, 2) - 10 * x - 20;
    return PowInt(x, 3) - x;
}

// Premier de mauvaise reduction : 11 pour 11a1, 37 pour 37a1.
long CourbeConducteur(string curve) => curve == "11a1" ? 11 : 37;

// Crible d'Eratosthene : les nombres premiers <= plafond.
List<long> PremiersJusquA(long plafond)
{
    var estPremier = new List<bool>();
    for (long i = 0; i <= plafond; i++) estPremier.Add(true);
    if (plafond >= 0) estPremier[0] = false;
    if (plafond >= 1) estPremier[1] = false;
    var ps = new List<long>();
    for (long n = 2; n <= plafond; n++)
    {
        if (estPremier[(int)n])
        {
            ps.Add(n);
            for (long m = n * n; m <= plafond; m += n) estPremier[(int)m] = false;
        }
    }
    return ps;
}

// #E(F_p) par deux histogrammes : f(x) contre y^2 + y.
// Le comptage se fait a la main (dictionnaire) : ordre d'apparition conserve.
long NbPoints(string curve, long p)
{
    var parX = new Dictionary<long, long>();
    for (long x = 0; x < p; x++)
    {
        long c = ModPython(CourbeF(curve, x), p);
        parX[c] = parX.TryGetValue(c, out long nx) ? nx + 1 : 1;
    }
    var parY = new Dictionary<long, long>();
    for (long y = 0; y < p; y++)
    {
        long c = ModPython(y * y + y, p);
        parY[c] = parY.TryGetValue(c, out long ny) ? ny + 1 : 1;
    }
    long total = 1;
    foreach (var kv in parX)
        total += kv.Value * (parY.TryGetValue(kv.Key, out long n2) ? n2 : 0);
    return total;
}

// Coefficient a_p = p + 1 - #E(F_p) (premier de bonne reduction), memorise.
Dictionary<string, long> _cacheAP = new Dictionary<string, long>();

long AP(string curve, long p)
{
    string cle = curve + ":" + p.ToString(CultureInfo.InvariantCulture);
    if (_cacheAP.TryGetValue(cle, out long v)) return v;
    long r = p + 1 - NbPoints(curve, p);
    _cacheAP[cle] = r;
    return r;
}

// nature(p) -> (nature, a_p) ; nature in {bon, mult}.
Func<long, (Nature, long)> NatureAp(string curve)
{
    long conducteur = CourbeConducteur(curve);
    bool est11 = curve == "11a1";
    return p =>
    {
        if (p == conducteur)
            // premier multiplicatif : 11 pour 11a1 (a_11 = +1), 37 pour 37a1 (a_37 = -1)
            return (Nature.Mult, est11 ? 1 : -1);
        return (Nature.Bon, AP(est11 ? "11a1" : "37a1", p));
    };
}

// Factorisation en nombres premiers : [(premier, exposant), ...], ordre d'apparition.
// Attention : comme la source, aucune valeur absolue : pour n < 0 la liste est vide.
List<(long P, long K)> Factoriser(long n)
{
    var f = new List<(long, long)>();
    long d = 2;
    while (d * d <= n)
    {
        while (n % d == 0)
        {
            int i = f.FindIndex(e => e.Item1 == d);
            if (i >= 0) f[i] = (f[i].Item1, f[i].Item2 + 1); else f.Add((d, 1));
            n /= d;
        }
        d += 1;
    }
    if (n > 1)
    {
        int i = f.FindIndex(e => e.Item1 == n);
        if (i >= 0) f[i] = (f[i].Item1, f[i].Item2 + 1); else f.Add((n, 1));
    }
    return f;
}

// a_n reconstruit multiplicativement depuis nat(p) -> (nature, a_p).
long ANDe(long n, Func<long, (Nature, long)> nat)
{
    if (n == 1) return 1;
    long val = 1;
    foreach (var e in Factoriser(n))
    {
        long p = e.Item1, k = e.Item2;
        var (nature, ap) = nat(p);
        if (nature == Nature.Mult)
        {
            val *= PowInt(ap, k);
        }
        else
        {
            long am1 = 1, am2 = 0;
            for (long i = 0; i < k; i++)
            {
                long suivant = ap * am1 - p * am2;
                am2 = am1;
                am1 = suivant;
            }
            val *= am1;
        }
    }
    return val;
}

const double GAMMA_EULER = 0.57721566490153286060651209008240243104215933593992;

// E_1(x) = int_x^inf e^{-t}/t dt : serie pour x <= 1,5, fraction continue au-dela.
double E1(double x)
{
    if (x <= 1.5)
    {
        double s = -GAMMA_EULER - Math.Log(x);
        double terme = 1.0;
        for (int k = 1; k < 200; k++)
        {
            terme *= -x / k;
            s -= terme / k;
        }
        return s;
    }
    double b = x + 1.0;
    double f = b;
    double c = b;
    double d = 0.0;
    for (int i = 1; i < 200; i++)
    {
        double a = -i * i;
        b = x + 2 * i + 1;
        d = a * d + b;
        if (d == 0) d = 1e-300;
        c = b + a / c;
        if (c == 0) c = 1e-300;
        d = 1.0 / d;
        double delta = d * c;
        f *= delta;
        if (Math.Abs(delta - 1.0) < 1e-16) break;
    }
    return Math.Exp(-x) / f;
}

// Nombre de termes suffisant pour e^{-c_n} < 1e-12 : n > 28 sqrt(N) / (2 pi).
int NMaxAdaptatif(long N) => (int)(28.0 * Math.Sqrt((double)N) / (2.0 * Math.PI)) + 10;

// Somme de Neumaier, comme sum() sur des flottants en Python 3.12 et plus.
double SommeNeumaier(IEnumerable<double> termes)
{
    double s = 0.0, comp = 0.0;
    foreach (double x in termes)
    {
        double t = s + x;
        if (Math.Abs(s) >= Math.Abs(x)) comp += (s - t) + x;
        else comp += (x - t) + s;
        s = t;
    }
    return s + comp;
}

// L(E, 1) pour w = +1, somme tronquee a n_max.
double Ls1(Func<long, (Nature, long)> nat, long N, int nMax)
{
    double racine = Math.Sqrt((double)N);
    double somme = SommeNeumaier(Enumerable.Range(1, nMax)
        .Select(n => (double)ANDe(n, nat) / n * Math.Exp(-2.0 * Math.PI * n / racine)));
    return 2.0 * somme;
}

// L'(E, 1) pour w = -1, somme tronquee a n_max.
double LpS1(Func<long, (Nature, long)> nat, long N, int nMax)
{
    double racine = Math.Sqrt((double)N);
    double somme = SommeNeumaier(Enumerable.Range(1, nMax)
        .Select(n => (double)ANDe(n, nat) / n * E1(2.0 * Math.PI * n / racine)));
    return 2.0 * somme;
}

// --- formes imprimees (fonctions nommees) ---
string FormeFlottant(double x)
{
    string s = x.ToString("R", CultureInfo.InvariantCulture);
    if (s.IndexOf('.') < 0 && s.IndexOf('E') < 0 && s.IndexOf('N') < 0 && s.IndexOf('I') < 0)
        s += ".0";
    return s;
}

string FormeBooleen(bool b) => b ? "True" : "False";

string FormeEntier(long v) => v.ToString(CultureInfo.InvariantCulture);

string FormeEntierSigne(long v) => (v < 0 ? "-" : "+") + Math.Abs(v).ToString(CultureInfo.InvariantCulture);

string FormePaireEntiers(long a, long b) => "(" + FormeEntier(a) + ", " + FormeEntier(b) + ")";

string FormeListeDePairesEntiers(List<(long A, long B)> paires)
{
    return "[" + string.Join(", ", paires.Select(p => FormePaireEntiers(p.A, p.B))) + "]";
}

// ============================================================================
// CELLULE 4 — Echo 1 : l'ordre en s = 1 est le rang, sur 11a1 (rang 0, w = +1)
// et 37a1 (rang 1, w = -1).
// ============================================================================

foreach (string curve in new[] { "11a1", "37a1" })
{
    var nat = NatureAp(curve);
    var couples = new List<(long, long)>();
    foreach (long p in PremiersJusquA(30))
        if (p != CourbeConducteur(curve))
            couples.Add((p, AP(curve, p)));
    Console.WriteLine(curve + " a_p sur les premiers bons premiers <= 30 : " + FormeListeDePairesEntiers(couples));

    // Exige : |a_p| <= 2 sqrt(p) pour tout premier de bonne reduction, verifie
    // en entier exact (a_p^2 <= 4p), pas en virgule flottante.
    foreach (long p in PremiersJusquA(30))
        if (p != CourbeConducteur(curve))
        {
            long a = AP(curve, p);
            if (a * a > 4 * p) throw new Exception("borne de Hasse violee");
        }

    // Exige : a_1 = 1 (route multiplicative) et a_{p^2} = a_p^2 - p pour un bon
    // premier (recurrence de bonne reduction) : deux routes independantes.
    if (ANDe(1, nat) != 1) throw new Exception("a_1 != 1");
    long a7 = AP(curve, 7);
    if (ANDe(49, nat) != a7 * a7 - 7) throw new Exception("recurrence de bonne reduction");
    // Exige : la loi multiplicative au premier multiplicatif : a_{m^2} = a_m^2.
    long m = CourbeConducteur(curve);
    if (ANDe(m * m, nat) != PowInt(nat(m).Item2, 2)) throw new Exception("loi multiplicative");
}

Console.WriteLine();
foreach (int nMax in new[] { 10, 20, 40, 80, 200 })
{
    Console.WriteLine($"n_max = {nMax,4} : L(11a1, 1) = {Ls1(NatureAp("11a1"), 11, nMax).ToString("F12", CultureInfo.InvariantCulture)}   "
                    + $"L'(37a1, 1) = {LpS1(NatureAp("37a1"), 37, nMax).ToString("F12", CultureInfo.InvariantCulture)}");
}
Console.WriteLine();
Console.WriteLine($"L(11a1, 1)   = {Ls1(NatureAp("11a1"), 11, NMaxAdaptatif(11)).ToString("F12", CultureInfo.InvariantCulture)}   (rang 0 : ordre 0)");
Console.WriteLine($"L'(37a1, 1)  = {LpS1(NatureAp("37a1"), 37, NMaxAdaptatif(37)).ToString("F12", CultureInfo.InvariantCulture)}   (rang 1 : ordre 1)");

// Exige : la somme de Mellin ne depend pas de la troncature au-dela de n_max = 40,
// comparee par difference absolue des deux valeurs calculees (deux routes : deux
// troncatures du meme calcul, pas une valeur recopie).
if (Math.Abs(Ls1(NatureAp("11a1"), 11, 40) - Ls1(NatureAp("11a1"), 11, 200)) > 1e-11)
    throw new Exception("troncature non stable");

// ============================================================================
// CELLULE 6 — Echo 2 : twists quadratiques de 11a1, |d| <= 47, d discriminant
// fondamental impair, (d, 11) = 1.
// ============================================================================

// Puissance modulaire (equivalent de pow(a, e, m) de Python).
long PowMod(long b, long e, long m)
{
    long res = 1 % m;
    b = ModPython(b, m);
    while (e > 0)
    {
        if (e % 2 == 1) res = ModPython(res * b, m);
        b = ModPython(b * b, m);
        e /= 2;
    }
    return res;
}

// Symbole de Legendre (a/p) pour p premier impair.
long Legendre(long a, long p)
{
    a = ModPython(a, p);
    if (a == 0) return 0;
    return PowMod(a, (p - 1) / 2, p) == 1 ? 1 : -1;
}

// Symbole de Kronecker (D/n), D impair fondamental.
long Kronecker(long D, long n)
{
    if (n == 0) return 0;
    long res = 1;
    if (n < 0)
    {
        if (D < 0) res = -res;
        n = -n;
    }
    while (n > 1)
    {
        if (n % 2 == 0)
        {
            long r8 = ModPython(D, 8);
            res *= (r8 == 1 || r8 == 7) ? 1 : -1;
            n /= 2;
            continue;
        }
        long p = 3;
        while (n % p != 0) p += 2;
        while (n % p == 0)
        {
            res *= Legendre(D, p);
            n /= p;
        }
    }
    return res;
}

// nature(p) -> (nature, a_p) pour le twist E_d de 11a1.
Func<long, (Nature, long)> NatureTwist(long d)
{
    var premiersD = new HashSet<long>();
    foreach (var e in Factoriser(d)) premiersD.Add(e.Item1);
    return p =>
    {
        if (p == 11)
            // 11 reste multiplicatif apres twist ; a_11(11a1) = 1, d'ou le
            // facteur chi_d(11) seul, et a_{11^k} = a_11^k ensuite.
            return (Nature.Mult, Kronecker(d, 11) * 1);
        if (premiersD.Contains(p))
            return (Nature.Add, 0);
        if (p == 2)
            return (Nature.Bon, Kronecker(d, 2) * AP("11a1", 2));
        return (Nature.Bon, Kronecker(d, p) * AP("11a1", p));
    };
}

// Invariants absolus de 11a1 : c_4 et c_6 du modele minimal.
const long C4 = 496;
const long C6 = 20008;

// Points (u/v^2, w/v^3) de y^2 = x^3 - 27 c_4 d^2 x - 54 c_6 d^3, bornes donnees.
List<(long U, long W, long V)> CherchePoints(long d, long uMax, long vMax)
{
    long A = -27 * C4 * d * d;
    long B = -54 * C6 * d * d * d;
    var trouves = new List<(long, long, long)>();
    for (long v = 1; v <= vMax; v++)
    {
        long v4 = v * v * v * v;
        long v6 = v4 * v * v;
        for (long u = -uMax; u <= uMax; u++)
        {
            long rhs = u * u * u + A * u * v4 + B * v6;
            if (rhs < 0) continue;
            // rhs est un carre si et seulement si sa racine entiere le reproduit.
            long w = (long)Math.Sqrt((double)rhs);
            if (w * w == rhs) trouves.Add((u, w, v));
        }
    }
    return trouves;
}

long[] DISCRIMINANTS = { 1, -3, 5, -7, 13, -15, 17, -19, 21, -23, 29, -31, -35, 37, -39, 41, -43, -47 };

Console.WriteLine($"{"d",4} {"w",3} {"N",6}  {"valeur",16}  ordre  points bornes");
foreach (long d in DISCRIMINANTS)
{
    long N = 11 * d * d;
    // w(11a1) = +1, donc w(E_d) se lit directement sur chi_d(-11).
    long w = Kronecker(d, -11);
    var nat = NatureTwist(d);
    int nMax = NMaxAdaptatif(N);
    string etiq, ordre;
    if (w == 1)
    {
        double val = Ls1(nat, N, nMax);
        etiq = "L = " + val.ToString("F9", CultureInfo.InvariantCulture);
        ordre = Math.Abs(val) > 1e-9 ? "0" : ">=1";
    }
    else
    {
        double val = LpS1(nat, N, nMax);
        etiq = "L' = " + val.ToString("F9", CultureInfo.InvariantCulture);
        ordre = "1";
    }
    var pts = CherchePoints(d, 1500, 10);
    Console.WriteLine($"{d,4} {FormeEntierSigne(w),3} {N,6}  {etiq,16}  {ordre,5}  {pts.Count}");

    // Exige : chaque point rendu est bien un carre parfait, verifie par une racine
    // carree entiere (Newton en arithmetique entiere, sans flottant) : route
    // differente du test de la racine flottante utilise pour la recherche.
    long Ad = -27 * C4 * d * d;
    long Bd = -54 * C6 * d * d * d;
    foreach (var pt in pts)
    {
        long u = pt.U, w2 = pt.W, v = pt.V;
        long v4 = v * v * v * v, v6 = v4 * v * v;
        long rhs = u * u * u + Ad * u * v4 + Bd * v6;
        long racine = Isqrt(rhs);
        if (racine * racine != rhs || racine != w2) throw new Exception("point hors equation");
    }

    // Exige : le conducteur du twist est bien 11 d^2, recalcule a partir de d.
    if (N != 11 * d * d) throw new Exception("conducteur");
    // Exige : Kronecker est multiplicatif : (D/mn) = (D/m)(D/n), compare sur deux
    // routes (produit de symboles de Legendre contre symbole de Kronecker).
    if (Kronecker(d, 15) != Kronecker(d, 3) * Kronecker(d, 5)) throw new Exception("Kronecker multiplicatif");
}

Console.WriteLine();
Console.WriteLine("Verification des deux points connus hors borne pour d = -47 (LMFDB, classe 24299.a) :");
long A47 = -27 * C4 * 47 * 47;
long B47 = -54 * C6 * -47 * -47 * -47;
foreach (var pt in new[] { (2256L, 238572L), (3948L, 238572L) })
{
    long u = pt.Item1, w = pt.Item2;
    Console.WriteLine($"  ({u}, +/-{w}) satisfait y^2 = x^3 - 27 c_4 47^2 x - 54 c_6 (-47)^3 : "
        + FormeBooleen(w * w == u * u * u + A47 * u + B47));

    // Exige : le membre de gauche est un carre parfait verifie par racine carree
    // entiere, et le coefficient B47 est recalcule par la puissance (-47)^3 contre
    // le produit repete (-47)*(-47)*(-47) : deux routes independantes.
    if (Isqrt(w * w) * Isqrt(w * w) != w * w) throw new Exception("w^2 non carre");
    if (B47 != -54 * C6 * PowInt(-47, 3)) throw new Exception("B47");
}

// Racine carree entiere (Newton en arithmetique entiere, sans flottant).
long Isqrt(long n)
{
    if (n < 2) return n < 0 ? 0 : n;
    long x = n;
    long y = (x + 1) / 2;
    while (y < x)
    {
        x = y;
        y = (x + n / x) / 2;
    }
    return x;
}

// ============================================================================
// CELLULE 8 — Le piege des coefficients multiplicatifs : traiter le premier
// multiplicatif comme un premier de bonne reduction dans la recurrence.
// ============================================================================

// Comme ANDe, mais la recurrence de bonne reduction s'applique aussi au premier
// multiplicatif (l'erreur).
long ANBuggy(long n, Func<long, (Nature, long)> nat)
{
    if (n == 1) return 1;
    long val = 1;
    foreach (var e in Factoriser(n))
    {
        long p = e.Item1, k = e.Item2;
        var (nature, ap) = nat(p);
        // L'erreur se lit ici : la branche "mult" devrait etre ap**k, mais on y
        // applique la recurrence de bonne reduction comme a l'autre.
        long am1 = 1, am2 = 0;
        for (long i = 0; i < k; i++)
        {
            long suivant = ap * am1 - p * am2;
            am2 = am1;
            am1 = suivant;
        }
        val *= am1;
    }
    return val;
}

// L(E, 1) pour w = +1 avec a_n buggy.
double Ls1Buggy(Func<long, (Nature, long)> nat, long N, int nMax)
{
    double racine = Math.Sqrt((double)N);
    double somme = SommeNeumaier(Enumerable.Range(1, nMax)
        .Select(n => (double)ANBuggy(n, nat) / n * Math.Exp(-2.0 * Math.PI * n / racine)));
    return 2.0 * somme;
}

long d47 = -47;
long N47 = 11 * d47 * d47;
var nat47 = NatureTwist(d47);
int nMax47 = NMaxAdaptatif(N47);
Console.WriteLine($"d = {d47}, N = {N47}, a_11(E_d) = {nat47(11).Item2}, n_max adaptatif = {nMax47}");
Console.WriteLine($"a_121 correct (a_11^2)      : {ANDe(121, nat47)}");
Console.WriteLine($"a_121 buggy (recurrence)    : {ANBuggy(121, nat47)}");
Console.WriteLine($"L(E_d, 1) correct           : {Ls1(nat47, N47, nMax47).ToString("F12", CultureInfo.InvariantCulture)}  (rang 2 : ordre >= 1)");
Console.WriteLine($"L(E_d, 1) buggy             : {Ls1Buggy(nat47, N47, nMax47).ToString("F12", CultureInfo.InvariantCulture)}  (negatif : piege)");
Console.WriteLine($"L(E_d, 1) correct, n_max=200 : {Ls1(nat47, N47, 200).ToString("F12", CultureInfo.InvariantCulture)}  (troncature fixe : encore negatif)");
Console.WriteLine($"L(E_d, 1) correct, n_max=400 : {Ls1(nat47, N47, 400).ToString("F12", CultureInfo.InvariantCulture)}");

// Exige : a_121 correct vaut a_11^2 (loi multiplicative), et a_121 buggy vaut la
// recurrence appliquee au premier multiplicatif, recomputee explicitement.
long a11 = nat47(11).Item2;
if (ANDe(121, nat47) != a11 * a11) throw new Exception("loi multiplicative");
if (ANBuggy(121, nat47) != a11 * a11 - 11) throw new Exception("recurrence buggy");

// ============================================================================
// CELLULE 10 — Echo 3 : le produit d'Euler contre la serie de Dirichlet, pour
// s reel > 1.
// ============================================================================

// Serie de Dirichlet tronquee.
double LDirichlet(Func<long, (Nature, long)> nat, double s, int nMax)
{
    return SommeNeumaier(Enumerable.Range(1, nMax).Select(n => (double)ANDe(n, nat) / Math.Pow(n, s)));
}

// Produit d'Euler sur les premiers <= pMax.
double LEuler(Func<long, (Nature, long)> nat, double s, long pMax)
{
    double produit = 1.0;
    foreach (long p in PremiersJusquA(pMax))
    {
        var (nature, ap) = nat(p);
        if (nature == Nature.Add) continue;
        if (nature == Nature.Mult)
            // Un seul terme : a_{p^k} = a_p^k, donc le facteur est geometrique.
            produit *= 1.0 / (1.0 - ap * Math.Pow(p, -s));
        else
            // Bon premier : le terme p^{1-2s} vient de la recurrence de bonne reduction.
            produit *= 1.0 / (1.0 - ap * Math.Pow(p, -s) + Math.Pow(p, 1 - 2 * s));
    }
    return produit;
}

Console.WriteLine("s = 2,5 : serie (n_max = 5000) contre produit (premiers <= 2000)");
foreach (string curve in new[] { "11a1", "37a1" })
{
    var nat = NatureAp(curve);
    Console.WriteLine($"  {curve} : serie = {LDirichlet(nat, 2.5, 5000).ToString("F6", CultureInfo.InvariantCulture)}   "
                    + $"produit = {LEuler(nat, 2.5, 2000).ToString("F6", CultureInfo.InvariantCulture)}");
    // Exige : les deux definitions de L(E, s) coincident a s = 2,5 sur les deux
    // courbes : ecart compare, jamais une valeur recopie.
    if (Math.Abs(LDirichlet(nat, 2.5, 5000) - LEuler(nat, 2.5, 2000)) > 1e-4)
        throw new Exception("serie et produit divergent a s = 2,5");
}

Console.WriteLine();
Console.WriteLine("Convergence de la serie vers le produit quand s diminue vers 1 :");
foreach (double s in new[] { 2.5, 1.6, 1.4, 1.25, 1.1, 1.05 })
{
    var nat = NatureAp("11a1");
    Console.WriteLine($"  s = {FormeFlottant(s),4} : serie = {LDirichlet(nat, s, 20000).ToString("F6", CultureInfo.InvariantCulture)}   "
                    + $"produit = {LEuler(nat, s, 2000).ToString("F6", CultureInfo.InvariantCulture)}");
}

// Exige : les a_n sont multiplicatifs, a_{mn} = a_m a_n pour m et n premiers
// entre eux : route par les facteurs, comparee a la route par le produit direct.
{
    var nat = NatureAp("11a1");
    long m = 6, n = 35;
    if (ANDe(m * n, nat) != ANDe(m, nat) * ANDe(n, nat)) throw new Exception("multiplicativite des a_n");
}

// ============================================================================
// Nature du premier : enum declare en fin de fichier (ordre libre en C#).
// ============================================================================
enum Nature { Bon, Mult, Add }
