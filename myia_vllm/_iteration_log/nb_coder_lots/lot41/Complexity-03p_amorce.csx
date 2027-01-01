// =============================================================================
// Amorce du spécifieur — jumeau C# du carnet
// Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb
// (35 cellules dont 9 de code ; blocs ci-dessous découpés par cellule source).
// Exécution : dotnet-script Complexity-03p_amorce.csx
// BCL seule : aucun #r, aucun paquet NuGet, aucun pont Python.NET, aucun réseau,
// aucune lecture de fichier, aucun tirage aléatoire, aucune figure, aucune
// mesure du temps.
// =============================================================================

// ---------------------------------------------------------------- CELLULE 0 ---
// Parametres + outillage commun : culture invariante, type `Fraction` exact
// (BigInteger + PGCD retire a la construction), type de formule, formes
// d'ecriture (booleen Python, flottant, exposant, groupes de milliers).
#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// Parameters
string BATCH_MODE = "true";

// Type rationnel exact : numerateur et denominateur en BigInteger, signe porte
// par le numerateur, denominateur strictement positif, PGCD retire a la
// construction (forme `fractions.Fraction` de Python).
readonly struct Fraction : IEquatable<Fraction>, IComparable<Fraction>
{
    public readonly BigInteger Num;
    public readonly BigInteger Den;

    public Fraction(BigInteger n, BigInteger d)
    {
        if (d.IsZero) throw new DivideByZeroException("Fraction : denominateur nul");
        if (d.Sign < 0) { n = -n; d = -d; }
        BigInteger g = BigInteger.GreatestCommonDivisor(BigInteger.Abs(n), d);
        if (g > BigInteger.One) { n /= g; d /= g; }
        Num = n;
        Den = d;
    }

    public Fraction(long n, long d) : this(new BigInteger(n), new BigInteger(d)) { }

    public static Fraction FromInt(long v) => new Fraction(v, 1);
    public static Fraction Zero => new Fraction(0, 1);
    public static Fraction One => new Fraction(1, 1);

    // `1 / a` : leve la meme erreur que Python sur un numerateur nul.
    public Fraction Inverse()
    {
        if (Num.IsZero) throw new DivideByZeroException("Fraction : division par zero");
        return new Fraction(Den, Num);
    }

    public Fraction Abs() => new Fraction(BigInteger.Abs(Num), Den);

    public static Fraction operator +(Fraction a, Fraction b) => new Fraction(a.Num * b.Den + b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator -(Fraction a, Fraction b) => new Fraction(a.Num * b.Den - b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator *(Fraction a, Fraction b) => new Fraction(a.Num * b.Num, a.Den * b.Den);
    public static Fraction operator /(Fraction a, Fraction b) => a * b.Inverse();
    public static Fraction operator /(Fraction a, long b) => a * FromInt(b).Inverse();
    public static Fraction operator -(Fraction a) => new Fraction(-a.Num, a.Den);

    public int CompareTo(Fraction o) => (Num * o.Den).CompareTo(o.Num * Den);
    public bool Equals(Fraction o) => Num == o.Num && Den == o.Den;
    public override bool Equals(object? o) => o is Fraction f && Equals(f);
    public override int GetHashCode() => HashCode.Combine(Num, Den);
    public static bool operator ==(Fraction a, Fraction b) => a.Equals(b);
    public static bool operator !=(Fraction a, Fraction b) => !a.Equals(b);
    public static bool operator <(Fraction a, Fraction b) => a.CompareTo(b) < 0;
    public static bool operator >(Fraction a, Fraction b) => a.CompareTo(b) > 0;
    public static bool operator <=(Fraction a, Fraction b) => a.CompareTo(b) <= 0;
    public static bool operator >=(Fraction a, Fraction b) => a.CompareTo(b) >= 0;
    public static bool operator <(Fraction a, long b) => a.CompareTo(FromInt(b)) < 0;
    public static bool operator >(Fraction a, long b) => a.CompareTo(FromInt(b)) > 0;
    public static bool operator <=(Fraction a, long b) => a.CompareTo(FromInt(b)) <= 0;
    public static bool operator >=(Fraction a, long b) => a.CompareTo(FromInt(b)) >= 0;

    // Forme `str` de Python : `3/10`, `13` (denominateur 1 absent).
    public string Str() =>
        Den.IsOne ? Num.ToString(CultureInfo.InvariantCulture)
                  : Num.ToString(CultureInfo.InvariantCulture) + "/" + Den.ToString(CultureInfo.InvariantCulture);

    // Forme `repr` de Python : `Fraction(1, 1)` (une espace apres la virgule).
    public string Repr() =>
        "Fraction(" + Num.ToString(CultureInfo.InvariantCulture) + ", " + Den.ToString(CultureInfo.InvariantCulture) + ")";

    public override string ToString() => Str();

    // `float(Fraction)` : conversion exacte vers le double le plus proche
    // (arrondi au plus proche, ex aequo pair) — comme `float()` de Python.
    public double ToDouble()
    {
        if (Num.IsZero) return 0.0;
        bool negatif = Num.Sign < 0;
        BigInteger n = BigInteger.Abs(Num);
        BigInteger d = Den;
        int nb = (int)n.GetBitLength();
        int db = (int)d.GetBitLength();
        int shift = nb - db;
        // e tel que 2^e <= v < 2^(e+1) : compare apres mise a la meme echelle.
        int e;
        if (shift >= 0) e = n >= (d << shift) ? shift : shift - 1;
        else e = (n << (-shift)) >= d ? shift : shift - 1;
        int decalage = 53 - e;
        BigInteger n2 = decalage >= 0 ? n << decalage : n;
        BigInteger d2 = decalage >= 0 ? d : d << (-decalage);
        BigInteger q = BigInteger.Divide(n2, d2);
        BigInteger r = n2 - q * d2;
        BigInteger k = q >> 1;                                      // partie entiere du significat
        bool impair = !q.IsEven;
        BigInteger reste = (impair ? d2 : BigInteger.Zero) + r;      // fraction < 1/2, = 1/2, > 1/2
        int cmp = reste.CompareTo(d2);
        BigInteger m;                                               // 53 bits significatifs
        if (cmp > 0) m = k + 1;
        else if (cmp == 0) m = k.IsEven ? k : k + 1;                // ex aequo : on garde le pair
        else m = k;
        double v = Math.ScaleB((double)m, e - 52);
        return negatif ? -v : v;
    }
}

// Forme booleenne de Python : `True` / `False` (jamais `true` / `false`).
static string FormeBooleen(bool b) => b ? "True" : "False";

// Forme d'un flottant : notation fixe, culture invariante, zero decimal conserve
// (`0.0`, jamais `0`). `largeur` aligne a droite comme `{:9.6f}` de Python.
static string FormeFlottant(double v, int decimales, int largeur = 0)
{
    string texte = v.ToString("F" + decimales.ToString(CultureInfo.InvariantCulture), CultureInfo.InvariantCulture);
    return largeur > 0 ? texte.PadLeft(largeur) : texte;
}

// Forme d'un flottant avec groupes de milliers, comme `{:,.0f}` de Python
// (`186,791`).
static string FormeFlottantGroupes(double v) => v.ToString("N0", CultureInfo.InvariantCulture);

// Forme d'un flottant en notation scientifique, comme `{:.<n>e}` de Python :
// mantisse a n decimales, `e` minuscule, signe explicite, exposant sur au moins
// deux chiffres (`1.07e-14`, `-8.216e-15`).
static string FormeExposant(double v, int decimales)
{
    string texte = v.ToString("E" + decimales.ToString(CultureInfo.InvariantCulture), CultureInfo.InvariantCulture);
    int i = texte.IndexOf('E');
    string mantisse = texte.Substring(0, i);
    int exposant = int.Parse(texte.Substring(i + 1), CultureInfo.InvariantCulture);
    string chiffres = Math.Abs(exposant).ToString(CultureInfo.InvariantCulture);
    if (chiffres.Length < 2) chiffres = "0" + chiffres;
    return mantisse + "e" + (exposant < 0 ? "-" : "+") + chiffres;
}

// Entier avec groupes de milliers (separateur virgule, comme `{:,}` de Python).
static string EntierAvecGroupes(long v) => v.ToString("N0", CultureInfo.InvariantCulture);

// Forme `repr` d'une matrice 2x2 de fractions : `[[Fraction(1, 1), ...], [...]]`.
static string FormeMatriceFractions(Fraction[,] m) =>
    "[[" + m[0, 0].Repr() + ", " + m[0, 1].Repr() + "], [" + m[1, 0].Repr() + ", " + m[1, 1].Repr() + "]]";

// Egalite de deux matrices 2x2 de fractions (element par element).
static bool EgalMatrice(Fraction[,] a, Fraction[,] b) =>
    a[0, 0] == b[0, 0] && a[0, 1] == b[0, 1] && a[1, 0] == b[1, 0] && a[1, 1] == b[1, 1];

// Formules booleennes quantifiees : arbre etiquete (cellule source 14).
abstract record Formule
{
    public sealed record Var(int I) : Formule;
    public sealed record Const(int B) : Formule;
    public sealed record Non(Formule F) : Formule;
    public sealed record Et(Formule A, Formule B) : Formule;
    public sealed record Ou(Formule A, Formule B) : Formule;
    public sealed record Exist(int I, Formule F) : Formule;
    public sealed record Pourtout(int I, Formule F) : Formule;
}

// ---------------------------------------------------------------- CELLULE 6 ---
// Le contrat du Corollaire F.3, recalcule en Fraction (pas de flottant pour les
// comparaisons).
long AU_M = 149597870700;                     // 1 UA en metres (p. 138)
long AN_S = 31557600;                         // 1 annee julienne en secondes (p. 138)
Fraction VITESSE_MAX_UA_AN = new Fraction(5, 64);   // (481b) : borne par 5/64 UA/an
Fraction KM_PAR_UA = new Fraction(AU_M, 1000);      // UA en km

Fraction vitesse_km_s = VITESSE_MAX_UA_AN * KM_PAR_UA / AN_S;
Console.WriteLine($"vitesse max = {vitesse_km_s.Str()} km/s = {FormeFlottant(vitesse_km_s.ToDouble(), 4)} km/s");
// Exige : la conversion (495) tient — seconde route, multiplications croisees
// (vitesse_km_s < 67/100), et non la comparaison de Fractions.
bool vitesse_sous_067 = vitesse_km_s.Num * 100 < 67 * vitesse_km_s.Den;
Console.WriteLine($"  < 0,67 km/s (eq. 495) : {FormeBooleen(vitesse_sous_067)}");

long T_STAR_AN = 1000000000;
long t_star_s = T_STAR_AN * AN_S;
Console.WriteLine($"t* = {T_STAR_AN} années juliennes = {t_star_s} s");

Console.WriteLine();
Console.WriteLine("Rapport de masses minimal m3/m1 >= 2^|Phi| :");
foreach (int taille_phi in new[] { 10, 20, 40 })
    Console.WriteLine($"  |Phi| = {taille_phi,2} : m3/m1 >= 2^{taille_phi} = {EntierAvecGroupes(1L << taille_phi)}");

// n = n(Phi) : parametre de taille de la formule ; constante du O fixee arbitrairement a 1.
Console.WriteLine();
Console.WriteLine("Ordre de grandeur (n = n(Phi), constante du O fixee arbitrairement a 1) : |I| ~ n^4 log2^2(2n) bits");
foreach (int n in new[] { 10, 20, 40, 80 })
{
    double n4 = (double)(n * n * n * n);
    double taille = n4 * Math.Pow(Math.Log2(2.0 * n), 2);
    double exposant = Math.Pow(taille, 0.2);          // |I|^delta avec delta = 1/5 (p. 12)
    // Exige : |I| ~ n^4 log2^2(2n) — seconde route, log2(2n) par ln(2n)/ln(2).
    double taille_route2 = n4 * Math.Pow(Math.Log(2.0 * n) / Math.Log(2.0), 2);
    _ = Math.Abs(taille - taille_route2) / taille < 1e-12;
    Console.WriteLine($"  n = {n,2} : |I| ~ {FormeFlottantGroupes(taille)} bits | |I|^(1/5) ~ {FormeFlottant(exposant, 1)} -> facteur 2^{FormeFlottant(exposant, 1)} ~ 10^{FormeFlottant(exposant * Math.Log10(2.0), 1)}");
}

// ---------------------------------------------------------------- CELLULE 9 ---
// Exercice 1 : les unites du corollaire, en Fraction.
static (Fraction, long, long, bool)? bornes_physiques(int taille_phi = 12)
{
    // TODO etudiant
    return null;
}

var r = bornes_physiques();
if (r is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    var (vitesse_km_s_exo, t_star_s_exo, m3_sur_m1_min, vitesse_sous_067_exo) = r.Value;
    Fraction attendu_v = new Fraction(5, 64) * new Fraction(149597870700, 31557600L * 1000);
    Console.WriteLine("vitesse_km_s exact : " + FormeBooleen(vitesse_km_s_exo == attendu_v));
    Console.WriteLine("t_star_s exact : " + FormeBooleen(t_star_s_exo == 1000000000L * 31557600));
    Console.WriteLine("m3/m1 min : " + FormeBooleen(m3_sur_m1_min == (1L << 12)));
    Console.WriteLine("vitesse < 67/100 : " + FormeBooleen(vitesse_sous_067_exo));
}

// ---------------------------------------------------------------- CELLULE 12 --
// Le jouet : la suite (a, b) rationnelle exacte, garde de domaine,
// observable y = 1/a + 1/b.
static (Fraction A, Fraction B) DEPART() => (new Fraction(2, 1), new Fraction(2, 1));
static Fraction SEUIL_DOMAINE() => new Fraction(1, 4);
static Fraction BORNE() => new Fraction(8, 1);

static bool dans_domaine(Fraction a, Fraction b) =>
    a.Abs() >= SEUIL_DOMAINE() && b.Abs() >= SEUIL_DOMAINE() &&
    a.Abs() <= BORNE() && b.Abs() <= BORNE();

// T(2) du papier : (a, b) -> (a, b + 1/a). `null` = ZeroDivisionError de la source.
static (Fraction A, Fraction B)? coup_0(Fraction a, Fraction b)
{
    if (a.Num.IsZero) return null;
    return (a, b + a.Inverse());
}

// T(4) du papier : (a, b) -> (a - 1/b, b). `null` = ZeroDivisionError de la source.
static (Fraction A, Fraction B)? coup_1(Fraction a, Fraction b)
{
    if (b.Num.IsZero) return null;
    return (a - b.Inverse(), b);
}

// Applique les coups bits (0 -> T(2), 1 -> T(4)) depuis DEPART.
// shift != 0 ajoute (s, s) a chaque etat (avant le coup si avant=true, apres sinon).
// Renvoie (a, b) au dernier etat dans le domaine, ou null si la suite en sort.
static (Fraction A, Fraction B)? etat_feuille(string bits, Fraction shift, bool avant)
{
    var depart = DEPART();
    Fraction a = depart.A;
    Fraction b = depart.B;
    foreach (char bit in bits)
    {
        if (avant)
        {
            a = a + shift;
            b = b + shift;
            if (!dans_domaine(a, b)) return null;
        }
        var coup = bit == '0' ? coup_0(a, b) : coup_1(a, b);
        if (coup is null) return null;
        a = coup.Value.A;
        b = coup.Value.B;
        if (!avant)
        {
            a = a + shift;
            b = b + shift;
        }
        if (!dans_domaine(a, b)) return null;
    }
    return (a, b);
}

// y = 1/a + 1/b : l'observable de feuille du jouet (choix de ce carnet).
static Fraction observable(Fraction a, Fraction b) => a.Inverse() + b.Inverse();

static Fraction? feuille(string bits, Fraction shift, bool avant)
{
    var etat = etat_feuille(bits, shift, avant);
    return etat is null ? null : observable(etat.Value.A, etat.Value.B);
}

// Table des 16 feuilles du jouet brut (4 coups).
Console.WriteLine("feuille | (a, b) a l'arrivee                | y = 1/a + 1/b | y > 1");
for (int i = 0; i < 16; i++)
{
    string bits = Convert.ToString(i, 2).PadLeft(4, '0');
    var etat = etat_feuille(bits, Fraction.Zero, false);
    if (etat is null)
    {
        Console.WriteLine($"  {bits} | hors domaine (aucune feuille)");
    }
    else
    {
        Fraction y = observable(etat.Value.A, etat.Value.B);
        // Exige : y > 1 — seconde route, comparaison numerateur/denominateur
        // (denominateur positif), et non la comparaison de Fractions.
        bool y_sup_1 = y.Num > y.Den;
        Console.WriteLine($"  {bits} | ({etat.Value.A.Str(),12}, {etat.Value.B.Str(),12}) | {FormeFlottant(y.ToDouble(), 6)} | {FormeBooleen(y_sup_1)}");
    }
}

// Trace du chemin 1111 : ou la suite sort-elle ?
{
    var depart = DEPART();
    Fraction a = depart.A;
    Fraction b = depart.B;
    Console.WriteLine();
    Console.WriteLine("Trace de 1111 :");
    Console.WriteLine($"  depart      : a = {a.Str()}, b = {b.Str()}");
    int i = 0;
    foreach (char bit in "1111")
    {
        var coup = bit == '0' ? coup_0(a, b) : coup_1(a, b);
        if (coup is null)
        {
            Console.WriteLine($"  coup {i + 1} ({bit}) : division par zero");
            break;
        }
        a = coup.Value.A;
        b = coup.Value.B;
        bool dans = dans_domaine(a, b);
        Console.WriteLine($"  coup {i + 1} ({bit}) : a = {a.Str()}, b = {b.Str()} | dans le domaine : {FormeBooleen(dans)}");
        if (!dans) break;
        i++;
    }
}

// ---------------------------------------------------------------- CELLULE 14 --
// La valeur V(Phi) par la recurrence (5), et la minimax du jouet sur le prefixe.
static Formule VAR(int i) => new Formule.Var(i);
static Formule CONST(int b) => new Formule.Const(b);
static Formule NON(Formule f) => new Formule.Non(f);
static Formule ET(Formule a, Formule b) => new Formule.Et(a, b);
static Formule OU(Formule a, Formule b) => new Formule.Ou(a, b);
static Formule EXIST(int i, Formule f) => new Formule.Exist(i, f);
static Formule POURTOUT(int i, Formule f) => new Formule.Pourtout(i, f);

static Formule equiv(Formule a, Formule b) => OU(ET(a, b), ET(NON(a), NON(b)));

// V_sigma(phi) par la recurrence (5) : 0 ou 1.
static int evalue(Formule f, Dictionary<int, int> sigma)
{
    switch (f)
    {
        case Formule.Var v:
            return sigma[v.I];
        case Formule.Const c:
            return c.B;
        case Formule.Non n:
            return 1 - evalue(n.F, sigma);
        case Formule.Et et:
            return Math.Min(evalue(et.A, sigma), evalue(et.B, sigma));
        case Formule.Ou ou:
            return Math.Max(evalue(ou.A, sigma), evalue(ou.B, sigma));
        case Formule.Exist ex:
        {
            var s0 = new Dictionary<int, int>(sigma) { [ex.I] = 0 };
            var s1 = new Dictionary<int, int>(sigma) { [ex.I] = 1 };
            return Math.Max(evalue(ex.F, s0), evalue(ex.F, s1));
        }
        case Formule.Pourtout pt:
        {
            var s0 = new Dictionary<int, int>(sigma) { [pt.I] = 0 };
            var s1 = new Dictionary<int, int>(sigma) { [pt.I] = 1 };
            return Math.Min(evalue(pt.F, s0), evalue(pt.F, s1));
        }
        default:
            throw new InvalidOperationException("forme de formule inconnue");
    }
}

// Le prefixe de quantificateurs, du plus externe au plus interne : [('E'|'A', var), ...].
static List<(string, int)> prefixe(Formule f)
{
    var sortie = new List<(string, int)>();
    while (true)
    {
        if (f is Formule.Exist e) { sortie.Add(("E", e.I)); f = e.F; continue; }
        if (f is Formule.Pourtout p) { sortie.Add(("A", p.I)); f = p.F; continue; }
        break;
    }
    return sortie;
}

// Minimax du jouet : E maximise, A minimise ; une branche hors domaine rend null.
static Fraction? minimax(List<(string, int)> pref, Dictionary<string, Fraction?> feuilles, string chemin)
{
    if (pref.Count == 0) return feuilles[chemin];
    var suite = new List<(string, int)>();
    for (int k = 1; k < pref.Count; k++) suite.Add(pref[k]);
    var vals = new List<Fraction?>();
    foreach (string b in new[] { "0", "1" })
        vals.Add(minimax(suite, feuilles, chemin + b));
    foreach (var v in vals) if (v is null) return null;
    Fraction acc = vals[0]!.Value;
    for (int k = 1; k < vals.Count; k++)
    {
        Fraction v = vals[k]!.Value;
        if (pref[0].Item1 == "E") { if (v > acc) acc = v; }
        else { if (v < acc) acc = v; }
    }
    return acc;
}

// Les 2^profondeur feuilles du jouet, indexees par le mot de bits.
static Dictionary<string, Fraction?> table_feuilles(int profondeur, Fraction shift, bool avant)
{
    var feuilles = new Dictionary<string, Fraction?>();
    for (int i = 0; i < (1 << profondeur); i++)
    {
        string bits = Convert.ToString(i, 2).PadLeft(profondeur, '0');
        feuilles[bits] = feuille(bits, shift, avant);
    }
    return feuilles;
}

var FORMULES = new List<(string Nom, Formule F)>
{
    ("1A  ∃X0 X0", EXIST(0, VAR(0))),
    ("1B  ∀X0 X0", POURTOUT(0, VAR(0))),
    ("EE  ∃X0∃X1 (X0∧X1)", EXIST(0, EXIST(1, ET(VAR(0), VAR(1))))),
    ("AE  ∀X0∃X1 (X0→X1)", POURTOUT(0, EXIST(1, OU(NON(VAR(0)), VAR(1))))),
    ("EA  ∃X0∀X1 (X0∨X1)", EXIST(0, POURTOUT(1, OU(VAR(0), VAR(1))))),
    ("AA  ∀X0∀X1 (X0∨X1)", POURTOUT(0, POURTOUT(1, OU(VAR(0), VAR(1))))),
    ("PIEGE ∃X0∀X1 (X0∧X1)", EXIST(0, POURTOUT(1, ET(VAR(0), VAR(1))))),
    ("1C  ∀X0∃X1∀X2∃X3 (…)", POURTOUT(0, EXIST(1, POURTOUT(2, EXIST(3, ET(equiv(VAR(0), VAR(1)), equiv(VAR(2), VAR(3)))))))),
    ("1D  ∀X0∃X1∀X2∀X3 (…)", POURTOUT(0, EXIST(1, POURTOUT(2, POURTOUT(3, ET(equiv(VAR(0), VAR(1)), equiv(VAR(2), VAR(3)))))))),
};

Console.WriteLine($"{"formule",-24} | V(Phi) | jouet brut                  | accord");
foreach (var (nom, f) in FORMULES)
{
    int v = evalue(f, new Dictionary<int, int>());
    var pref = prefixe(f);
    Fraction? y = minimax(pref, table_feuilles(pref.Count, Fraction.Zero, false), "");
    if (y is null)
    {
        Console.WriteLine($"{nom,-24} | {v,6} | {"HORS DOMAINE",-27} | -");
    }
    else
    {
        // Exige : y > 1 — seconde route, numerateur contre denominateur.
        bool y_sup_1 = y.Value.Num > y.Value.Den;
        string jouet = $"y = {FormeFlottant(y.Value.ToDouble(), 6)}, y>1 = {FormeBooleen(y_sup_1)}";
        string accord = y_sup_1 == (v == 1) ? "oui" : "NON";
        Console.WriteLine($"{nom,-24} | {v,6} | {jouet,-27} | {accord}");
    }
}

// ---------------------------------------------------------------- CELLULE 17 --
// Exercice 2 : la valeur V(Phi) sur une formule dont le corps n'a pas ete evalue.
Formule FORMULE_EXERCICE = EXIST(4, POURTOUT(5, OU(ET(VAR(4), NON(VAR(5))), ET(NON(VAR(4)), VAR(5)))));

static int? valeur_phi_exercice(Formule formule)
{
    // TODO etudiant
    return null;
}

var r2 = valeur_phi_exercice(FORMULE_EXERCICE);
if (r2 is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    int? piege = valeur_phi_exercice(FORMULES[6].F);
    int? un_c = valeur_phi_exercice(FORMULES[7].F);
    Console.WriteLine($"FORMULE_EXERCICE : {r2.Value} | attendu 0 | ok = {FormeBooleen(r2.Value == 0)}");
    Console.WriteLine($"PIEGE : {piege} | attendu 0 | ok = {FormeBooleen(piege == 0)}");
    Console.WriteLine($"1C : {un_c} | attendu 1 | ok = {FormeBooleen(un_c == 1)}");
}

// ---------------------------------------------------------------- CELLULE 19 --
// Le jouet modifie par un shift constant s : (a, b) -> (a, b) + (s, s) apres chaque coup.
static List<(Fraction S, bool Avant, Dictionary<string, Fraction?> Feuilles)> balayage_shifts(Fraction pas, Fraction borne)
{
    var valides = new List<(Fraction, bool, Dictionary<string, Fraction?>)>();
    Fraction s = -borne;
    while (s <= borne)
    {
        foreach (bool avant in new[] { false, true })
        {
            var fe = table_feuilles(4, s, avant);
            bool tousDansLeDomaine = true;
            foreach (var kv in fe) if (kv.Value is null) tousDansLeDomaine = false;
            if (tousDansLeDomaine) valides.Add((s, avant, fe));
        }
        s = s + pas;
    }
    return valides;
}

var valides = balayage_shifts(new Fraction(1, 100), new Fraction(10, 100));
Console.WriteLine($"reglages qui gardent les 16 feuilles dans le domaine : {valides.Count}");
foreach (var (s, avant, fe) in valides)
{
    Fraction y_c = minimax(prefixe(FORMULES[7].F), fe, "")!.Value;
    Fraction y_d = minimax(prefixe(FORMULES[8].F), fe, "")!.Value;
    // Exige : la separation 1C > 1 et 1D <= 1 — seconde route, numerateur contre
    // denominateur (denominateur positif).
    bool c_sup_1 = y_c.Num > y_c.Den;
    bool d_inf_1 = y_d.Num <= y_d.Den;
    Console.WriteLine($"  s = {s.Str(),6} ({(avant ? "avant" : "apres")}) : 1C y = {FormeFlottant(y_c.ToDouble(), 6)} | 1D y = {FormeFlottant(y_d.ToDouble(), 6)} | 1C>1: {FormeBooleen(c_sup_1)} | 1D<=1: {FormeBooleen(d_inf_1)}");
}

// Le reglage retenu : s = -1/20, shift ajoute APRES chaque coup.
Fraction S_RETENU = new Fraction(-1, 20);
var fe_mod = table_feuilles(4, S_RETENU, false);
Console.WriteLine();
Console.WriteLine("Table modifiee (s = -1/20, apres chaque coup) :");
Console.WriteLine("feuille | y modifie  | y > 1");
var bitsTries = new List<string>(fe_mod.Keys);
bitsTries.Sort(StringComparer.Ordinal);
foreach (string bits in bitsTries)
{
    Fraction y = fe_mod[bits]!.Value;
    bool y_sup_1 = y.Num > y.Den;
    Console.WriteLine($"  {bits} | {FormeFlottant(y.ToDouble(), 6, 9)} | {FormeBooleen(y_sup_1)}");
}

Console.WriteLine();
Console.WriteLine("Les neuf formules sous le jouet modifie :");
foreach (var (nom, f) in FORMULES)
{
    int v = evalue(f, new Dictionary<int, int>());
    var pref = prefixe(f);
    var fe_n = table_feuilles(pref.Count, S_RETENU, false);
    Fraction? y = minimax(pref, fe_n, "");
    if (y is null)
    {
        Console.WriteLine($"{nom,-24} | V(Phi) = {v} | HORS DOMAINE");
    }
    else
    {
        bool y_sup_1 = y.Value.Num > y.Value.Den;
        Console.WriteLine($"{nom,-24} | V(Phi) = {v} | y = {FormeFlottant(y.Value.ToDouble(), 6)} | y>1 = {FormeBooleen(y_sup_1)} | accord = {FormeBooleen(y_sup_1 == (v == 1))}");
    }
}

// ---------------------------------------------------------------- CELLULE 24 --
// Rejeu algebrique des formules de l'annexe A (p. 16-17), en flottants puis en
// Fractions exactes.
static double g_theta(double t) => 6.0 * (t - 1.0) * (t + 1.0) * (t + 1.0) * (t + 1.0) - t * t;

// Equation (6) : 6(theta - 1)(theta + 1)^3 = theta^2, unique racine dans (1, 11/10).
double lo = 1.0, hi = 1.1;
for (int _ = 0; _ < 200; _++)
{
    double mid = (lo + hi) / 2;
    if (g_theta(mid) < 0) lo = mid; else hi = mid;
}
double theta = (lo + hi) / 2;
Console.WriteLine($"theta = {FormeFlottant(theta, 12)} | g(theta) = {FormeExposant(g_theta(theta), 3)} | dans (1, 11/10) : {FormeBooleen(1 < theta && theta < 1.1)}");

// Les cinq transformations Tblock,y (16a-e), dans l'ordre, et le point fixe (-1, 1)
// (Lemme A.1(1)).
static (double A, double B) tblock(double y, double a, double b)
{
    double t = 1 - 1 / Math.Sqrt(1 + y);                        // (16a)
    a = a + t; b = b + t;
    b = b + 1 / a;                                              // (16b)
    double u = Math.Sqrt(1 + y) - 2 + 2 / Math.Sqrt(1 + y);      // (16c)
    a = a + u; b = b + u;
    a = a - 1 / b;                                              // (16d)
    a = a + t; b = b + t;                                       // (16e)
    return (a, b);
}

// Ttwo,y = Tblock,y o Tblock,1/y
static (double A, double B) ttwo(double y, double a, double b)
{
    var inter = tblock(1 / y, a, b);
    return tblock(y, inter.A, inter.B);
}

foreach (var (y, nom) in new[] { (theta, "theta"), (1 / theta, "1/theta") })
{
    var (a, b) = tblock(y, -1.0, 1.0);
    Console.WriteLine($"Tblock,y(-1, 1) pour y = {nom,-7} : ({FormeFlottant(a, 9)}, {FormeFlottant(b, 9)}) | = (-1, 1) : {FormeBooleen(Math.Abs(a + 1) < 1e-9 && Math.Abs(b - 1) < 1e-9)}");
    var (a2, b2) = ttwo(y, -1.0, 1.0);
    Console.WriteLine($"Ttwo,y(-1, 1)   pour y = {nom,-7} : ({FormeFlottant(a2, 9)}, {FormeFlottant(b2, 9)}) | = (-1, 1) : {FormeBooleen(Math.Abs(a2 + 1) < 1e-9 && Math.Abs(b2 - 1) < 1e-9)}");
}

// Equation (4) : DTtwo,y(-1,1) = I2 + (1 + 1/y)^2 (y,1)^T (1,-y), puis changement
// de base ((1,theta),(theta,1)).
static double[,] dt_two(double y)
{
    double c = Math.Pow(1 + 1 / y, 2);
    return new double[,] { { 1 + c * y, -c * y * y }, { c, 1 - c * y } };
}

double[,] B = { { 1.0, theta }, { theta, 1.0 } };
double det = B[0, 0] * B[1, 1] - B[0, 1] * B[1, 0];
double[,] B_inv = { { B[1, 1] / det, -B[0, 1] / det }, { -B[1, 0] / det, B[0, 0] / det } };

static double[,] mul(double[,] A, double[,] C)
{
    var out_ = new double[2, 2];
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
        {
            double s = 0;
            for (int k = 0; k < 2; k++) s += A[i, k] * C[k, j];
            out_[i, j] = s;
        }
    return out_;
}

foreach (var (y, nom, attendu) in new[]
{
    (1 / theta, "y = 1/theta -> [0]", new double[,] { { 1.0, 1.0 / 6.0 }, { 0.0, 1.0 } }),
    (theta, "y = theta   -> [1]", new double[,] { { 1.0, 0.0 }, { -1.0 / 6.0, 1.0 } }),
})
{
    double[,] M = dt_two(y);
    double[,] C = mul(mul(B_inv, M), B);
    double err = 0;
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
        {
            double d = Math.Abs(C[i, j] - attendu[i, j]);
            if (d > err) err = d;
        }
    Console.WriteLine($"{nom} : B^-1 DT B = [[{FormeFlottant(C[0, 0], 6)}, {FormeFlottant(C[0, 1], 6)}], [{FormeFlottant(C[1, 0], 6)}, {FormeFlottant(C[1, 1], 6)}]] | ecart max = {FormeExposant(err, 2)}");
}

// Matrices (15a) et (15b), en Fraction : produits directs, ecarts a I et inverses exacts.
var M0 = new Fraction[,] { { new Fraction(1, 1), new Fraction(1, 6) }, { new Fraction(0, 1), new Fraction(1, 1) } };
var M1 = new Fraction[,] { { new Fraction(1, 1), new Fraction(0, 1) }, { new Fraction(-1, 6), new Fraction(1, 1) } };
var I2 = new Fraction[,] { { new Fraction(1, 1), new Fraction(0, 1) }, { new Fraction(0, 1), new Fraction(1, 1) } };

static Fraction[,] mulF(Fraction[,] A, Fraction[,] C)
{
    var out_ = new Fraction[2, 2];
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
        {
            Fraction s = Fraction.Zero;
            for (int k = 0; k < 2; k++) s = s + A[i, k] * C[k, j];
            out_[i, j] = s;
        }
    return out_;
}

Fraction[,] P01 = mulF(M0, M1), P10 = mulF(M1, M0);
Console.WriteLine();
Console.WriteLine("[0] = " + FormeMatriceFractions(M0));
Console.WriteLine("[1] = " + FormeMatriceFractions(M1));
Console.WriteLine("[0][1] = " + FormeMatriceFractions(P01));
Console.WriteLine("[1][0] = " + FormeMatriceFractions(P10));
var D01 = new Fraction[,] { { P01[0, 0] - I2[0, 0], P01[0, 1] - I2[0, 1] }, { P01[1, 0] - I2[1, 0], P01[1, 1] - I2[1, 1] } };
var D10 = new Fraction[,] { { P10[0, 0] - I2[0, 0], P10[0, 1] - I2[0, 1] }, { P10[1, 0] - I2[1, 0], P10[1, 1] - I2[1, 1] } };
Console.WriteLine("[0][1] - I = " + FormeMatriceFractions(D01));
Console.WriteLine("[1][0] - I = " + FormeMatriceFractions(D10));
Fraction e01 = Fraction.Zero, e10 = Fraction.Zero;
for (int i = 0; i < 2; i++)
    for (int j = 0; j < 2; j++)
    {
        Fraction d01 = (P01[i, j] - I2[i, j]).Abs();
        Fraction d10 = (P10[i, j] - I2[i, j]).Abs();
        if (d01 > e01) e01 = d01;
        if (d10 > e10) e10 = d10;
    }
Console.WriteLine($"ecarts maximaux a l'identite : e01 = {e01.Str()}, e10 = {e10.Str()}");
var N0 = new Fraction[,] { { new Fraction(1, 1), new Fraction(-1, 6) }, { new Fraction(0, 1), new Fraction(1, 1) } };
var N1 = new Fraction[,] { { new Fraction(1, 1), new Fraction(0, 1) }, { new Fraction(1, 6), new Fraction(1, 1) } };
var prod0 = mulF(M0, N0);
var prod1 = mulF(M1, N1);
Console.WriteLine("[0] * son inverse exact = " + FormeMatriceFractions(prod0) + " | = I : " + FormeBooleen(EgalMatrice(prod0, I2)));
Console.WriteLine("[1] * son inverse exact = " + FormeMatriceFractions(prod1) + " | = I : " + FormeBooleen(EgalMatrice(prod1, I2)));
Console.WriteLine("Les produits [0][1] et [1][0] s'ecartent de l'identite des le premier ordre (ecart max 1/6).");

// ---------------------------------------------------------------- CELLULE 27 --
// Exercice 3 : le carre d'une lettre.
static (Fraction[,], Fraction[,], Fraction, Fraction)? carres_lettres()
{
    // TODO etudiant
    return null;
}

var r3 = carres_lettres();
if (r3 is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    var (P00, P11, e00, e11) = r3.Value;
    var attendu_00 = new Fraction[,] { { new Fraction(1, 1), new Fraction(1, 3) }, { new Fraction(0, 1), new Fraction(1, 1) } };
    var attendu_11 = new Fraction[,] { { new Fraction(1, 1), new Fraction(0, 1) }, { new Fraction(-1, 3), new Fraction(1, 1) } };
    Console.WriteLine($"P00 correct : {FormeBooleen(EgalMatrice(P00, attendu_00))} | P11 correct : {FormeBooleen(EgalMatrice(P11, attendu_11))}");
    Console.WriteLine($"ecarts = {e00.Str()} {e11.Str()} | egaux a 1/3 : {FormeBooleen(e00 == new Fraction(1, 3) && e11 == new Fraction(1, 3))}");
}
