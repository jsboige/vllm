// Amorce du spécifieur — GameTheory-04l-Complexite-PPAD (jumeau C#, BCL seule).
// Chaque bloc « Cellule N » correspond à une cellule de code du carnet source
// MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-Python.ipynb
// (cellules de code : 2, 4, 6, 8 ; les six autres cellules sont du markdown).
#nullable enable
using System.Globalization;
using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ---------------------------------------------------------------- type Fraction
// Rationnel exact : couple (numérateur, dénominateur) réduit au pgcd, dénominateur
// strictement positif. Les gains de la cellule 8 sont donc comparés EXACTEMENT
// (indifférence du support), jamais à une tolérance flottante.
readonly struct Fraction : IEquatable<Fraction>, IComparable<Fraction>
{
    public BigInteger Num { get; }
    public BigInteger Den { get; }

    public Fraction(long num, long den) : this((BigInteger)num, (BigInteger)den) { }

    public Fraction(BigInteger num, BigInteger den)
    {
        // Invariant : dénominateur non nul, strictement positif, fraction réduite.
        if (den.IsZero) { throw new ArgumentException("denominateur nul"); }
        if (den.Sign < 0) { num = -num; den = -den; }
        BigInteger g = BigInteger.GreatestCommonDivisor(BigInteger.Abs(num), den);
        if (g > BigInteger.One) { num /= g; den /= g; }
        Num = num;
        Den = den;
    }

    public static Fraction Zero => new(0, 1);
    public static Fraction One => new(1, 1);

    public static Fraction operator +(Fraction a, Fraction b) => new(a.Num * b.Den + b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator -(Fraction a, Fraction b) => new(a.Num * b.Den - b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator *(Fraction a, Fraction b) => new(a.Num * b.Num, a.Den * b.Den);
    public static Fraction operator /(Fraction a, Fraction b) => new(a.Num * b.Den, a.Den * b.Num);

    public bool Equals(Fraction other) => Num == other.Num && Den == other.Den;
    public override bool Equals(object? obj) => obj is Fraction f && Equals(f);
    public override int GetHashCode() => HashCode.Combine(Num, Den);
    public static bool operator ==(Fraction a, Fraction b) => a.Equals(b);
    public static bool operator !=(Fraction a, Fraction b) => !a.Equals(b);

    // Comparaison par produit en croix : jamais de division, donc jamais d'arrondi.
    public static bool operator >(Fraction a, Fraction b) => a.Num * b.Den > b.Num * a.Den;
    public static bool operator <(Fraction a, Fraction b) => a.Num * b.Den < b.Num * a.Den;
    public static bool operator >=(Fraction a, Fraction b) => !(a < b);
    public static bool operator <=(Fraction a, Fraction b) => !(a > b);
    public int CompareTo(Fraction other) => (Num * other.Den).CompareTo(other.Num * Den);

    // Rendu de la fraction : numérateur seul si le dénominateur vaut 1, sinon
    // « num/den ». C'est le rendu d'un rationnel, pas une réimpression de
    // la représentation Python (celle-ci porte un nom de type : Fraction(-1, 2)).
    public override string ToString() => Den.IsOne
        ? Num.ToString(CultureInfo.InvariantCulture)
        : $"{Num.ToString(CultureInfo.InvariantCulture)}/{Den.ToString(CultureInfo.InvariantCulture)}";
}

// ------------------------------------------------- cellule 2 : équilibre 2x2
// Équilibre mixte intérieur d'un jeu 2x2, en fractions exactes.
// p = probabilité de la première action du joueur Ligne ;
// q = probabilité de la première action du joueur Colonne.
// p rend les deux actions de Colonne indifférentes : ce sont donc les gains
// de Colonne (B) qui fixent p. q rend les deux actions de Ligne
// indifférentes : ce sont les gains de Ligne (A) qui fixent q.
static (Fraction p, Fraction q) equilibre_mixte_2x2(long[,] A, long[,] B)
{
    long a = A[0, 0], b = A[0, 1], c = A[1, 0], d = A[1, 1];
    long e = B[0, 0], f = B[0, 1], g = B[1, 0], h = B[1, 1];
    // Colonne indifférente : p*e + (1-p)*g = p*f + (1-p)*h
    Fraction p = new Fraction(h - g, e - f - g + h);
    // Ligne indifférente : q*a + (1-q)*b = q*c + (1-q)*d
    Fraction q = new Fraction(d - b, a - b - c + d);
    return (p, q);
}

// Pierre-papier-ciseaux : gain de Ligne, B est l'opposé
long[,] A_rps = new long[,] { { 0, -1, 1 }, { 1, 0, -1 }, { -1, 1, 0 } };
// Matching Pennies (jeu 2x2)
long[,] A_mp = new long[,] { { 1, -1 }, { -1, 1 } };
long[,] B_mp = new long[,] { { -1, 1 }, { 1, -1 } };

// ============================================================ Cellule 2
var (p, q) = equilibre_mixte_2x2(A_mp, B_mp);
Console.WriteLine($"Matching Pennies : Ligne joue {p} / {Fraction.One - p}, Colonne joue {q} / {Fraction.One - q}");

// Exige : p et q sont recalculés par un regroupement différent des mêmes
// termes (le dénominateur est réécrit (e-f)-(g-h) et (a-b)-(c-d)) : les deux
// routes doivent coïncider exactement.
{
    long a = A_mp[0, 0], b = A_mp[0, 1], c = A_mp[1, 0], d = A_mp[1, 1];
    long e = B_mp[0, 0], f = B_mp[0, 1], g = B_mp[1, 0], h = B_mp[1, 1];
    Fraction pSecondeRoute = new Fraction(h - g, (e - f) - (g - h));
    Fraction qSecondeRoute = new Fraction(d - b, (a - b) - (c - d));
    if (p != pSecondeRoute || q != qSecondeRoute)
    {
        throw new Exception("Les deux routes de l'équilibre mixte divergent.");
    }
}

// Exige : le profil (p, 1-p) / (q, 1-q) laisse bien les deux joueurs
// indifférents — c'est la condition d'équilibre, vérifiée sur les gains
// eux-mêmes et non sur la formule qui les a produits.
{
    Fraction un = Fraction.One;
    Fraction gainColonneAction1 = p * new Fraction(B_mp[0, 0], 1) + (un - p) * new Fraction(B_mp[1, 0], 1);
    Fraction gainColonneAction2 = p * new Fraction(B_mp[0, 1], 1) + (un - p) * new Fraction(B_mp[1, 1], 1);
    Fraction gainLigneAction1 = q * new Fraction(A_mp[0, 0], 1) + (un - q) * new Fraction(A_mp[0, 1], 1);
    Fraction gainLigneAction2 = q * new Fraction(A_mp[1, 0], 1) + (un - q) * new Fraction(A_mp[1, 1], 1);
    if (gainColonneAction1 != gainColonneAction2 || gainLigneAction1 != gainLigneAction2)
    {
        throw new Exception("Le profil calculé n'est pas un équilibre de Nash.");
    }
}

// RPS : équilibre symétrique, vérifié par le vérificateur de la cellule 8
Console.WriteLine("Pierre-papier-ciseaux : équilibre (1/3, 1/3, 1/3) pour les deux joueurs");

// ============================================================ Cellule 4
Console.WriteLine($"{"n",3}  {"supports par joueur",20}  {"paires a tester",18}");
for (int n = 2; n <= 10; n++)
{
    long supports = (1L << n) - 1;
    Console.WriteLine($"{n,3}  {supports,20}  {supports * supports,18}");

    // Exige : le nombre de supports non vides est recompté par énumération des
    // sous-ensembles (masques de bits), et le nombre de paires par la somme,
    // sur chaque support, du nombre de supports non vides.
    int sousEnsembles = 0;
    for (int masque = 0; masque < (1 << n); masque++) { if (masque != 0) { sousEnsembles++; } }
    if (sousEnsembles != supports)
    {
        throw new Exception($"Nombre de supports inattendu pour n = {n}.");
    }
    long paires = 0;
    for (int masque = 0; masque < (1 << n); masque++) { if (masque != 0) { paires += sousEnsembles; } }
    if (paires != supports * supports)
    {
        throw new Exception($"Nombre de paires inattendu pour n = {n}.");
    }
}

// ============================================================ Cellule 6
// succ[i] = successeur de i, ou -1 si aucun. Retourne (sources, puits, legal).
static (List<int> sources, List<int> puits, bool legal) analyser(int[] succ)
{
    int n = succ.Length;
    var entrants = new int[n];
    foreach (int j in succ) { if (j != -1) { entrants[j]++; } }
    bool legal = entrants.All(e => e <= 1);
    var sources = new List<int>();
    var puits = new List<int>();
    for (int i = 0; i < n; i++)
    {
        if (succ[i] != -1 && entrants[i] == 0) { sources.Add(i); }
        if (succ[i] == -1 && entrants[i] == 1) { puits.Add(i); }
    }
    return (sources, puits, legal);
}

// Deux chaînes : 0 -> 1 -> 2 et 4 -> 5 ; le sommet 3 est isolé
int[] succ = new[] { 1, 2, -1, -1, 5, -1 };
var (sources, puits, legal) = analyser(succ);
Console.WriteLine($"Graphe légal : {legal} ; sources : {string.Join(", ", sources)} ; puits : {string.Join(", ", puits)}");
Console.WriteLine($"Parité : nombre de sources ({sources.Count}) == nombre de puits ({puits.Count})");

// Exige : les sources et les puits sont recomptés par une seconde route — la
// liste des prédécesseurs (un sommet est source s'il n'a aucun prédécesseur et
// un arc sortant ; il est puits s'il a exactement un prédécesseur et aucun
// arc sortant).
{
    var predecesseurs = new List<int>[succ.Length];
    for (int i = 0; i < succ.Length; i++) { predecesseurs[i] = new List<int>(); }
    for (int i = 0; i < succ.Length; i++) { if (succ[i] != -1) { predecesseurs[succ[i]].Add(i); } }
    var sourcesSecondeRoute = new List<int>();
    var puitsSecondeRoute = new List<int>();
    for (int i = 0; i < succ.Length; i++)
    {
        if (succ[i] != -1 && predecesseurs[i].Count == 0) { sourcesSecondeRoute.Add(i); }
        if (succ[i] == -1 && predecesseurs[i].Count == 1) { puitsSecondeRoute.Add(i); }
    }
    if (!sources.SequenceEqual(sourcesSecondeRoute) || !puits.SequenceEqual(puitsSecondeRoute))
    {
        throw new Exception("Les deux routes du décompte des points finaux divergent.");
    }
}

// Suivre la chaîne depuis la source donnée 0
var chaine = new List<int> { 0 };
int courant = 0;
while (succ[courant] != -1) { courant = succ[courant]; chaine.Add(courant); }
Console.WriteLine($"Depuis la source 0 : {string.Join(" -> ", chaine)} (puits atteint)");

// Exige : la chaîne suit bien les arcs (chaque maillon est l.successeur du
// précédent), elle part d'une source et aboutit à un puits.
{
    for (int i = 1; i < chaine.Count; i++)
    {
        if (succ[chaine[i - 1]] != chaine[i]) { throw new Exception("La chaîne ne suit pas les arcs."); }
    }
    if (!sources.Contains(chaine[0])) { throw new Exception("La chaîne ne part pas d'une source."); }
    if (!puits.Contains(chaine[chaine.Count - 1])) { throw new Exception("La chaîne n'aboutit pas à un puits."); }
}

// Contrôle négatif : un graphe illégal (deux arcs entrants sur le sommet 2) est rejeté
var (_, _, legalIllegal) = analyser(new[] { 2, 2, -1 });
Console.WriteLine($"Graphe illégal (deux entrants) rejeté : {!legalIllegal}");

// Exige : le rejet vient bien du décompte direct des arcs entrants sur le
// sommet 2 (deux arcs), et non d'un accident de la fonction.
{
    int entrantsSurDeux = 0;
    foreach (int j in new[] { 2, 2, -1 }) { if (j == 2) { entrantsSurDeux++; } }
    if (entrantsSurDeux != 2 || legalIllegal) { throw new Exception("Le graphe illégal n'est pas rejeté pour la bonne raison."); }
}

// ============================================================ Cellule 8
// Les gains attendus de chaque action contre la stratégie mixte adverse.
static List<Fraction> gains_ligne(long[,] A, Fraction[] q)
{
    var gains = new List<Fraction>();
    for (int i = 0; i < A.GetLength(0); i++)
    {
        Fraction acc = Fraction.Zero;
        for (int j = 0; j < q.Length; j++) { acc = acc + new Fraction(A[i, j], 1) * q[j]; }
        gains.Add(acc);
    }
    return gains;
}

static List<Fraction> gains_colonne(long[,] B, Fraction[] p)
{
    var gains = new List<Fraction>();
    for (int j = 0; j < B.GetLength(1); j++)
    {
        Fraction acc = Fraction.Zero;
        for (int i = 0; i < p.Length; i++) { acc = acc + new Fraction(B[i, j], 1) * p[i]; }
        gains.Add(acc);
    }
    return gains;
}

// Un profil mixte (p, q) est un équilibre de Nash ssi chaque action
// dans le support est optimale contre la stratégie adverse, et aucune
// action hors support ne rapporte strictement plus.
static (bool ok, string raison) verifier_equilibre(long[,] A, long[,] B, Fraction[] p, Fraction[] q)
{
    var cotes = new (string nom, List<Fraction> gains, Fraction[] strat)[]
    {
        ("Ligne", gains_ligne(A, q), p),
        ("Colonne", gains_colonne(B, p), q),
    };
    foreach (var (nom, gains, strat) in cotes)
    {
        var dans = new List<Fraction>();
        for (int i = 0; i < strat.Length; i++) { if (strat[i] > Fraction.Zero) { dans.Add(gains[i]); } }
        if (dans.Count == 0 || dans.Any(g => g != dans[0]))
        {
            return (false, $"{nom} : actions du support non indifferentes ({string.Join(", ", dans)})");
        }
        var hors = new List<Fraction>();
        for (int i = 0; i < strat.Length; i++) { if (strat[i] == Fraction.Zero) { hors.Add(gains[i]); } }
        if (hors.Count > 0 && hors.Max() > dans[0])
        {
            return (false, $"{nom} : action hors support strictement meilleure");
        }
    }
    return (true, "indifference dans les supports, aucune deviation profitable");
}

// Contrôle positif : l'équilibre du pierre-papier-ciseaux
long[,] B_rps = new long[,] { { 0, 1, -1 }, { -1, 0, 1 }, { 1, -1, 0 } };
var (ok, raison) = verifier_equilibre(A_rps, B_rps,
    new[] { new Fraction(1, 3), new Fraction(1, 3), new Fraction(1, 3) },
    new[] { new Fraction(1, 3), new Fraction(1, 3), new Fraction(1, 3) });
Console.WriteLine($"Contrôle positif (1/3, 1/3, 1/3) : {(ok ? "VERIFIE" : "REJETE")} — {raison}");

// Exige : les gains du contrôle positif sont recalculés par une seconde route —
// une stratégie uniforme rend chaque gain égal à la moyenne de la ligne
// correspondante, qui vaut 0 sur le pierre-papier-ciseaux.
{
    var gains = gains_ligne(A_rps, new[] { new Fraction(1, 3), new Fraction(1, 3), new Fraction(1, 3) });
    for (int i = 0; i < A_rps.GetLength(0); i++)
    {
        int sommeLigne = 0;
        for (int j = 0; j < A_rps.GetLength(1); j++) { sommeLigne += (int)A_rps[i, j]; }
        Fraction moyenne = new Fraction(sommeLigne, A_rps.GetLength(1));
        if (gains[i] != moyenne || gains[i] != Fraction.Zero)
        {
            throw new Exception($"Les deux routes du gain de la ligne {i} divergent.");
        }
    }
}

// Contrôle négatif : une revendication fausse doit être rejetée, pas décorative
(ok, raison) = verifier_equilibre(A_rps, B_rps,
    new[] { new Fraction(1, 2), new Fraction(1, 2), new Fraction(0, 1) },
    new[] { new Fraction(1, 2), new Fraction(1, 2), new Fraction(0, 1) });
Console.WriteLine($"Contrôle négatif (1/2, 1/2, 0) : {(ok ? "VERIFIE" : "REJETE")} — {raison}");

// Exige : le rejet porte bien sur l'indifférence du support — les deux gains
// du support sont -1/2 et 1/2, donc distincts (calcul direct par la somme
// des deux actions jouées), et le message cite ces deux gains.
{
    var gains = gains_ligne(A_rps, new[] { new Fraction(1, 2), new Fraction(1, 2), new Fraction(0, 1) });
    Fraction gainAction1 = new Fraction(A_rps[0, 0], 2) + new Fraction(A_rps[0, 1], 2);
    Fraction gainAction2 = new Fraction(A_rps[1, 0], 2) + new Fraction(A_rps[1, 1], 2);
    if (gains[0] != gainAction1 || gains[1] != gainAction2) { throw new Exception("Les gains du contrôle négatif divergent."); }
    if (gainAction1 != new Fraction(-1, 2) || gainAction2 != new Fraction(1, 2)) { throw new Exception("Les gains du support ne sont pas -1/2 et 1/2."); }
    if (gainAction1 == gainAction2) { throw new Exception("Le contrôle négatif ne rejette plus rien."); }
    if (!raison.Contains("non indifferentes")) { throw new Exception("Le motif du rejet a changé."); }
}
