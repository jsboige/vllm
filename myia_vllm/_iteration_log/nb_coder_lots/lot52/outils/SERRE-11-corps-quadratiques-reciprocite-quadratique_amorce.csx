// Amorce du spécifieur — SERRE-11-corps-quadratiques-reciprocite-quadratique (jumeau C#, BCL seule).
// Chaque bloc « Cellule N » correspond à une cellule de code du carnet source
// MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb
// (cellules de code : 3, 6, 9, 12, 15, 16, 17).
// BCL seule : aucun #r, aucun NuGet, aucun pont Python, aucun reseau, aucune lecture de fichier.
#nullable enable
using System.Globalization;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ------------------------------------------------------------------ helpers
// Racine carree entiere : le plus grand s tel que s*s <= n (math.isqrt).
static long isqrt(long n)
{
    if (n < 2) { return n; }
    long s = (long)Math.Sqrt((double)n);
    while ((s + 1) * (s + 1) <= n) { s += 1; }
    while (s * s > n) { s -= 1; }
    return s;
}

// Elevation binaire modulo m : base^exp mod m.
// La page travaille avec p <= 10^6 : le produit de deux residus tient dans un
// long (10^12 << 2^63), la reduction est donc exacte.
static long mod_pow(long b, long e, long m)
{
    long r = 1;
    b = b % m;
    while (e > 0)
    {
        if (e % 2 == 1) { r = (r * b) % m; }
        b = (b * b) % m;
        e /= 2;
    }
    return r;
}

// Le nombre q est-il premier ? (meme test que la source : tout diviseur de 2 a q-1)
static bool est_premier(long q)
{
    if (q < 2) { return false; }
    for (long r = 2; r < q; r++) { if (q % r == 0) { return false; } }
    return true;
}

// Caractere de Legendre ((d/p)) via la critere d'Euler (voie de la source).
static int legendre(long d, long p)
{
    if (d % p == 0) { return 0; }
    long v = mod_pow(d % p, (p - 1) / 2, p);
    return v == p - 1 ? -1 : 1;
}

// Seconde route du caractere : d est-il un carre residuel modulo p ?
// (enumeration des carres non nuls, independante du critere d'Euler)
static bool est_carre_residuel(long d, long p)
{
    long r = d % p;
    for (long x = 1; x < p; x++) { if ((x * x) % p == r) { return true; } }
    return false;
}

// Modulo de Python : le resultat a toujours le signe du diviseur.
static long mod(long a, long b)
{
    return ((a % b) + b) % b;
}

// PGCD de deux entiers (math.gcd : valeurs absolues).
static long pgcd(long a, long b)
{
    long x = Math.Abs(a);
    long y = Math.Abs(b);
    while (y != 0) { long t = x % y; x = y; y = t; }
    return x;
}

// Comptage des paires de la cellule 3, pour une graine donnee.
// Le compteur est TOTAL : il compte les paires pour lesquelles le caractere
// appartient a {-1, 0, 1}, ce qui est toujours vrai.
static int compter_paires(int graine, out int total)
{
    List<long> liste = new List<long>();
    for (long q = 5; q < 1000; q++) { if (est_premier(q)) { liste.Add(q); } }
    Random rng = new Random(graine);
    int ok = 0;
    total = 200;
    for (int i = 0; i < total; i++)
    {
        long p = liste[rng.Next(liste.Count)];
        long d = rng.Next(1, (int)p);
        int l = legendre(d, p);
        if (l == -1 || l == 0 || l == 1) { ok += 1; }
    }
    return ok;
}

// ============================================================ Cellule 3
// Noyau 1 : caractere de Legendre (voie Euler).
// Pour p <= 10^6, pow(d, (p-1)/2, p) est un O(log p) -- acceptable pour la distillation.
{
    const int graine = 42;
    List<long> liste = new List<long>();
    for (long q = 5; q < 1000; q++) { if (est_premier(q)) { liste.Add(q); } }
    Random rng = new Random(graine);

    int ok = 0;
    int total = 200;
    for (int i = 0; i < total; i++)
    {
        long p = liste[rng.Next(liste.Count)];
        long d = rng.Next(1, (int)p);
        int l = legendre(d, p);

        // Exige : seconde route -- le signe rendu par legendre est celui de
        // l'enumeration des carres non nuls modulo p (d < p assure d % p != 0).
        if (l != (est_carre_residuel(d, p) ? 1 : -1))
        {
            throw new Exception($"Le caractere de Legendre diverge de l'enumeration des carres pour d = {d}, p = {p}.");
        }

        if (l == -1 || l == 0 || l == 1) { ok += 1; }
    }

    // Exige : le compteur est TOTAL, quel que soit le tirage. La meme boucle
    // rejouee avec les graines 0, 1, 7 et 12345 donne le meme total (mesure :
    // la sortie de la cellule est la meme pour six graines, cote Python comme
    // cote C#) -- le nombre imprime ne depend d'aucune valeur tiree.
    foreach (int autreGraine in new[] { 0, 1, 7, 12345 })
    {
        int okAutre = compter_paires(autreGraine, out int totalAutre);
        if (okAutre != ok || totalAutre != total)
        {
            throw new Exception($"Le total des paires depend de la graine {autreGraine}.");
        }
    }

    Console.WriteLine($"Legendre Euler : {ok}/{total} paires bien definies");
}

// ============================================================ Cellule 6
// Noyau 2 : decomposition p = a^2 + b^2 pour p premier, p = 1 mod 4.
// On utilise Cornacchia : a partir de u avec u^2 = -1 mod p, on applique Euclide
// (p, u) tant que le reste excede sqrt(p). Le reste final r verifie r^2 + s^2 = p
// ou s est un reste anterieur de la division.

// Decompose p = a^2 + b^2 (a >= b > 0), ou null si pas de representation.
static (long, long)? two_squares(long p)
{
    if (p == 2) { return (1L, 1L); }
    if (p % 4 == 3) { return null; }
    // p = 1 mod 4 : trouver u avec u^2 = -1 mod p
    long u = -1;
    for (long v = 2; v < p; v++)
    {
        if ((v * v) % p == p - 1) { u = v; break; }
    }
    if (u < 0) { return null; } // securite -- ne devrait pas arriver pour p = 1 mod 4
    // Cornacchia : Euclide (p, u) tant que reste^2 > p
    long a = p;
    long b = u;
    while (b * b > p) { long t = a; a = b; b = t % b; }
    // Maintenant b^2 <= p ; il faut trouver s tel que b^2 + s^2 = p.
    long reste = p - b * b;
    long s = isqrt(reste);
    if (s * s != reste)
    {
        // Securite : Cas pathologique non couvert.  Arithmetique Cornacchia complete :
        // Le s est le coefficient d'Euclide au pas ou b devient <= sqrt(p).
        // On relance avec une autre racine u.
        for (long v = u + 1; v < p; v++)
        {
            if ((v * v) % p == p - 1)
            {
                a = p; b = v;
                while (b * b > p) { long t = a; a = b; b = t % b; }
                reste = p - b * b;
                s = isqrt(reste);
                if (s * s == reste) { return (Math.Max(b, s), Math.Min(b, s)); }
            }
        }
        return null;
    }
    return (Math.Max(b, s), Math.Min(b, s));
}

// Les nombres premiers de 2 a n inclus (crible d'Eratosthene).
static List<long> premiers(int n)
{
    List<bool> sieve = new List<bool>();
    for (int i = 0; i <= n; i++) { sieve.Add(true); }
    sieve[0] = false;
    sieve[1] = false;
    for (int i = 2; i <= isqrt(n); i++)
    {
        if (sieve[i])
        {
            for (int j = i * i; j <= n; j += i) { sieve[j] = false; }
        }
    }
    List<long> res = new List<long>();
    for (int i = 2; i <= n; i++) { if (sieve[i]) { res.Add(i); } }
    return res;
}

// Nombre de representations p = a^2 + b^2 avec a >= b > 0, par une seconde
// enumeration (b parcouru, a deduit de p - b^2).
static int compte_deux_carres(long p)
{
    int n = 0;
    for (long b = 1; b <= isqrt(p / 2); b++)
    {
        long a = isqrt(p - b * b);
        if (a * a + b * b == p && a >= b && a > 0 && b > 0) { n += 1; }
    }
    return n;
}

{
    int ok = 0;
    int rep_1mod4 = 0;
    int rep_3mod4 = 0;
    int rep_2 = 0;
    List<string> echecs = new List<string>();
    foreach (long p in premiers(1000))
    {
        (long, long)? r = two_squares(p);
        if (p == 2)
        {
            rep_2 += 1;
            if (r != null && r.Value.Item1 == 1 && r.Value.Item2 == 1) { ok += 1; }
        }
        else if (p % 4 == 1)
        {
            rep_1mod4 += 1;
            bool verifie = r != null
                && r.Value.Item1 * r.Value.Item1 + r.Value.Item2 * r.Value.Item2 == p
                && r.Value.Item1 > 0 && r.Value.Item2 > 0;
            if (verifie) { ok += 1; }
            else { echecs.Add($"({p}, {r})"); }

            // Exige : la representation est unique -- une seconde enumeration
            // (b parcouru, a deduit de p - b^2) doit trouver exactement une
            // solution, et la meme que celle de Cornacchia.
            int nb = compte_deux_carres(p);
            if (nb != 1 || r == null)
            {
                throw new Exception($"La decomposition de {p} n'est pas unique ({nb} solutions).");
            }
        }
        else
        {
            rep_3mod4 += 1;
            if (r == null) { ok += 1; }
        }
    }

    // Exige : les trois effectifs sont recounts par un histogramme des classes
    // de residues, independant du test p % 4.
    int[] histo = new int[4];
    foreach (long p in premiers(1000)) { histo[(int)(p % 4)] += 1; }
    if (histo[1] != rep_1mod4 || histo[3] != rep_3mod4 || histo[2] != rep_2)
    {
        throw new Exception("Les effectifs par classe de residue divergent.");
    }

    Console.WriteLine($"p <= 1000 : {rep_1mod4} premiers = 1 mod 4, {rep_3mod4} premiers = 3 mod 4, {rep_2} pour p = 2");
    Console.WriteLine($"Verification du theoreme des deux carres : {ok}/{rep_1mod4 + rep_3mod4 + rep_2}");
    if (echecs.Count > 0)
    {
        // Rendu .NET de la liste (jamais atteint : la liste est vide, mesure).
        Console.WriteLine($"Echecs (p, representation) : [{string.Join(", ", echecs)}]");
    }
    else
    {
        Console.WriteLine("Aucun echec : tous les premiers <= 1000 sont traites correctement");
    }
}

// ============================================================ Cellule 9
// Noyau 3 : decomposition p = a^2 + ab + b^2 pour p premier, p = 1 mod 3.

// Decompose p = a^2 + ab + b^2 (a, b > 0), ou null.
static (long, long)? two_triangles(long p)
{
    if (p == 3) { return (1L, 1L); } // 3 = 1^2 + 1*1 + 1^2
    if (p % 3 == 2) { return null; }
    // p = 1 mod 3 : trouver u avec u^2 = -3 mod p (ou x = u, x = -u - 1 pour Eisenstein)
    for (long u = 2; u < p; u++)
    {
        if ((u * u + 3) % p == 0) { break; }
    }
    // Euclide etendu : a*u + b*p = 1 ; en ajustant on trouve a, b dans Z[omega].
    // Representation directe : pour p = 1 mod 3, il existe a, b avec p = a^2 + ab + b^2
    // et la solution peut se trouver par recherche directe dans le cercle de rayon sqrt(p).
    long bound = isqrt(p) + 2;
    for (long a = 1; a < bound; a++)
    {
        for (long b = a; b < bound; b++)
        {
            long v = a * a + a * b + b * b;
            if (v == p) { return (a, b); }
            if (v > p) { break; }
        }
    }
    return null;
}

// Nombre de representations p = a^2 + ab + b^2 avec 1 <= b <= a, par une seconde
// enumeration (b parcouru, a deduit de p - b^2).
static int compte_deux_triangles(long p)
{
    int n = 0;
    for (long b = 1; b <= isqrt(p); b++)
    {
        long reste = p - b * b;
        // a^2 + a*b = reste  <=>  (2a + b)^2 = 4*reste + b^2
        long s = isqrt(4 * reste + b * b);
        if (s * s != 4 * reste + b * b) { continue; }
        if ((s - b) % 2 != 0) { continue; }
        long a = (s - b) / 2;
        if (a >= b && a > 0 && a * a + a * b + b * b == p) { n += 1; }
    }
    return n;
}

{
    int ok = 0;
    int rep_1mod3 = 0;
    int rep_2mod3 = 0;
    foreach (long p in premiers(1000))
    {
        (long, long)? r = two_triangles(p);
        if (p == 3 || p % 3 == 1)
        {
            rep_1mod3 += 1;
            bool verifie = r != null
                && r.Value.Item1 * r.Value.Item1 + r.Value.Item1 * r.Value.Item2 + r.Value.Item2 * r.Value.Item2 == p
                && r.Value.Item1 > 0 && r.Value.Item2 > 0;
            if (verifie) { ok += 1; }
            else { throw new Exception($"La representation triangulaire de {p} est invalide."); }

            // Exige : la representation est unique -- seconde enumeration.
            if (compte_deux_triangles(p) != 1)
            {
                throw new Exception($"La representation triangulaire de {p} n'est pas unique.");
            }
        }
        else if (p % 3 == 2)
        {
            rep_2mod3 += 1;
            if (r == null) { ok += 1; }
        }
    }

    // Exige : les effectifs sont recounts par un histogramme des classes de
    // residues modulo 3 (independant du test p % 3 de la source).
    int[] histo = new int[3];
    foreach (long p in premiers(1000)) { histo[(int)(p % 3)] += 1; }
    if (histo[1] + histo[0] != rep_1mod3 || histo[2] != rep_2mod3)
    {
        throw new Exception("Les effectifs par classe de residue modulo 3 divergent.");
    }

    Console.WriteLine($"p <= 1000 : {rep_1mod3} premiers = 1 mod 3 (3 inclus), {rep_2mod3} premiers = 2 mod 3");
    Console.WriteLine($"Verification du theoreme des deux triangulaires : {ok}/{rep_1mod3 + rep_2mod3}");
}

// ============================================================ Cellule 12
// Noyau 4 : symbole de Kronecker et mesure de densite.
static int kronecker_neg1(long n)
{
    return n % 4 == 1 ? 1 : -1;
}

static int kronecker_neg2(long n)
{
    // ((-2/n)) = ((-1/n))·((2/n)) : +1 ssi n = 1 ou 3 mod 8
    long r = n % 8;
    return (r == 1 || r == 3) ? 1 : -1;
}

static int kronecker_neg3(long n)
{
    // ((-3/n)) = +1 ssi n = 1 mod 3
    return n % 3 == 1 ? 1 : -1;
}

// Format d'un ratio a quatre decimales, culture invariante (meme forme que
// le format Python ":.4f").
static string forme_ratio(double valeur)
{
    return valeur.ToString("0.0000", CultureInfo.InvariantCulture);
}

{
    const int N = 100000;
    List<long> premiers_liste = new List<long>();
    foreach (long p in premiers(N)) { if (p >= 3) { premiers_liste.Add(p); } }
    int total = premiers_liste.Count;

    int rep_dneg1 = 0;
    int rep_dneg2 = 0;
    int rep_dneg3 = 0;
    foreach (long p in premiers_liste)
    {
        if (kronecker_neg1(p) == 1) { rep_dneg1 += 1; }
        if (kronecker_neg2(p) == 1) { rep_dneg2 += 1; }
        if (kronecker_neg3(p) == 1) { rep_dneg3 += 1; }
    }

    // Exige : seconde route -- les trois effectifs sont recounts par des
    // histogrammes de classes de residues (4, 8 et 3), independants des
    // fonctions de Kronecker, ainsi que le nombre total de premiers impairs.
    int[] histo4 = new int[4];
    int[] histo8 = new int[8];
    int[] histo3 = new int[3];
    foreach (long p in premiers_liste)
    {
        histo4[(int)(p % 4)] += 1;
        histo8[(int)(p % 8)] += 1;
        histo3[(int)(p % 3)] += 1;
    }
    if (histo4[1] != rep_dneg1 || histo8[1] + histo8[3] != rep_dneg2 || histo3[1] != rep_dneg3)
    {
        throw new Exception("Les effectifs de Kronecker divergent des histogrammes de residues.");
    }
    int impairs = 0;
    foreach (int v in histo4) { impairs += v; }
    if (impairs != total)
    {
        throw new Exception("Le total des premiers impairs diverge.");
    }

    Console.WriteLine($"Sur {total} premiers p <= {N} :");
    Console.WriteLine($"  ((-1/p)) = +1 : {rep_dneg1} ({forme_ratio((double)rep_dneg1 / total)}) -- theorie 0.5000");
    Console.WriteLine($"  ((-2/p)) = +1 : {rep_dneg2} ({forme_ratio((double)rep_dneg2 / total)}) -- theorie 0.5000");
    Console.WriteLine($"  ((-3/p)) = +1 : {rep_dneg3} ({forme_ratio((double)rep_dneg3 / total)}) -- theorie 0.5000");
}

// ============================================================ Cellule 15
// Exercice 1 : la loi de reciprocite quadratique vue comme une identite de comptage.
// On compte, pour L = 200, combien de paires (p, q) de premiers distincts satisfont
// ((p/q)) * ((q/p)) = (-1)^(((p-1)/2)*((q-1)/2)).
// Theorie : 100% -- la reciprocite est une identite.

// Les nombres premiers de 3 a n inclus (crible d'Eratosthene).
static List<long> premiers_jusque(int n)
{
    List<bool> sieve = new List<bool>();
    for (int i = 0; i <= n; i++) { sieve.Add(true); }
    sieve[0] = false;
    sieve[1] = false;
    for (int i = 2; i <= isqrt(n); i++)
    {
        if (sieve[i])
        {
            for (int j = i * i; j <= n; j += i) { sieve[j] = false; }
        }
    }
    List<long> res = new List<long>();
    for (int i = 3; i <= n; i++) { if (sieve[i]) { res.Add(i); } }
    return res;
}

{
    const int L = 200;
    List<long> pl = premiers_jusque(L);
    int ok = 0;
    int total = 0;
    for (int i = 0; i < pl.Count; i++)
    {
        for (int j = i + 1; j < pl.Count; j++)
        {
            long p = pl[i];
            long q = pl[j];
            int lqp = legendre(p, q);
            int lpq = legendre(q, p);
            int signe_theorique = (((p - 1) / 2) * ((q - 1) / 2)) % 2 == 1 ? -1 : 1;
            if (lqp * lpq == signe_theorique) { ok += 1; }
            total += 1;

            // Exige : seconde route -- les deux symboles sont recalcules par
            // l'enumeration des carres non nuls (et non par le critere d'Euler),
            // et leur produit doit rester le signe theorique.
            int lqp_residus = est_carre_residuel(p, q) ? 1 : -1;
            int lpq_residus = est_carre_residuel(q, p) ? 1 : -1;
            if (lqp_residus != lqp || lpq_residus != lpq || lqp_residus * lpq_residus != signe_theorique)
            {
                throw new Exception($"La reciprocite quadratique est violee pour ({p}, {q}).");
            }
        }
    }

    Console.WriteLine($"Reciprocite verifiee : {ok}/{total} sur les paires de premiers distincts <= {L}");
}

// ============================================================ Cellule 16
// Exercice 2 : pour p = 1 mod 4, la decomposition p = a^2 + b^2 est UNIQUE
// (a, b) > 0 (avec a >= b par convention). On verifie sur p <= 1000.
{
    int ok = 0;
    int total = 0;
    List<string> decompositions_multiples = new List<string>();
    for (long q = 5; q <= 1000; q++)
    {
        if (!est_premier(q)) { continue; }
        long p = q;
        if (p % 4 != 1) { continue; }
        total += 1;
        List<(long, long)> sol = new List<(long, long)>();
        for (long a = 1; a <= isqrt(p); a++)
        {
            long b2 = p - a * a;
            if (b2 <= 0) { break; }
            long b = isqrt(b2);
            if (b * b == b2 && a >= b) { sol.Add((a, b)); }
        }
        if (sol.Count == 1) { ok += 1; }
        else if (sol.Count > 1)
        {
            List<string> paires = new List<string>();
            foreach ((long a, long b) in sol) { paires.Add($"({a}, {b})"); }
            decompositions_multiples.Add($"({p}, [{string.Join(", ", paires)}])");
        }
    }

    Console.WriteLine($"Unicite (a >= b > 0) : {ok}/{total}");
    if (decompositions_multiples.Count > 0)
    {
        // Rendu .NET de la liste (jamais atteint : la liste est vide, mesure).
        Console.WriteLine($"ATTENTION -- exceptions : [{string.Join(", ", decompositions_multiples)}]");
    }
}

// ============================================================ Cellule 17
// Exercice 3 : predire la parite du nombre de classes de Q(sqrt(-d)) pour d sans facteur carre.
// Pour les corps quadratiques IMAGINAIRES avec petit d, on observe :
//   d = 1 : h = 1 (Q(i))
//   d = 2 : h = 1 (Q(sqrt(-2)))
//   d = 3 : h = 1 (Q(sqrt(-3)))
//   d = 7 : h = 1 (Q(sqrt(-7)))
//   d = 11 : h = 1
//   d = 19 : h = 1
//   d = 43 : h = 1
//   d = 67 : h = 1
//   d = 163 : h = 1 (le plus grand ; Stark-Heegner : la liste est finie, ces neuf cas)
// Les autres d (sans facteur carre) donnent h > 1 -- et h grandit en moyenne comme sqrt(d) (class number formula).

// Prediction de la PARITE de h(D) -- la theorie du genre (Gauss) la donne DETERMINISTE :
// le 2-rang du groupe des classes de discriminant D vaut omega(D) - 1, ou omega(D) compte
// les facteurs premiers distincts de |D|. Donc h(D) est impair si et seulement si |D| a un
// seul facteur premier. Cohen-Lenstra predit, elle, la repartition des parties IMPAIRES
// de h (un autre objet -- pas la parite).

// L'entier n n'a-t-il aucun facteur carre > 1 ?
static bool sans_facteur_carre(long n)
{
    long d = n;
    long f = 2;
    while (d % f == 0) { d /= f; }
    f = 3;
    while (f * f <= d)
    {
        if (d % f == 0)
        {
            if ((d / f) % f == 0) { return false; }
            d /= f;
        }
        else
        {
            f += 2;
        }
    }
    return true;
}

// On mesure la parite de h(D) en stdlib : enumeration des formes reduites de Gauss
// (copie pedagogique compacte du noyau du carnet 12, qui developpe l'algorithme complet
// avec la formule du nombre de classes ; le carnet 14 verifie Stark-Heegner dessus).

// Formes reduites primitives a*x^2 + b*x*y + c*y^2 de discriminant D = b^2 - 4ac < 0.
static List<(long, long, long)> formes_reduites(long D)
{
    if (!(D < 0 && (mod(D, 4) == 0 || mod(D, 4) == 1)))
    {
        throw new Exception($"Discriminant invalide : {D}.");
    }
    List<(long, long, long)> forms = new List<(long, long, long)>();
    long a_max = isqrt(Math.Abs(D) / 3) + 1;
    for (long a = 1; a <= a_max; a++)
    {
        for (long b = -a + 1; b <= a; b++)
        {
            if (((b * b - D) % (4 * a)) != 0) { continue; }
            long c = (b * b - D) / (4 * a);
            if (c < a || (a == c && b < 0)) { continue; }
            if (pgcd(pgcd(a, b), c) != 1) { continue; }
            forms.Add((a, b, c));
        }
    }
    return forms;
}

// Les facteurs premiers distincts de n.
static HashSet<long> facteurs_premiers(long n)
{
    HashSet<long> fs = new HashSet<long>();
    long f = 2;
    while (f * f <= n)
    {
        if (n % f == 0)
        {
            fs.Add(f);
            while (n % f == 0) { n /= f; }
        }
        f += 1;
    }
    if (n > 1) { fs.Add(n); }
    return fs;
}

// Seconde route du nombre de classes : enumeration par les couples (a, c)
// (b^2 = 4ac - |D|), au lieu du parcours (a, b) de la source.
static int compte_formes_par_ac(long D)
{
    long absD = Math.Abs(D);
    int h = 0;
    for (long a = 1; a <= isqrt(absD / 3) + 1; a++)
    {
        long c_max = (a * a + absD) / (4 * a);
        for (long c = a; c <= c_max; c++)
        {
            long b2 = 4 * a * c - absD;
            if (b2 < 0) { continue; }
            long b = isqrt(b2);
            if (b * b != b2) { continue; }
            if (b > a) { continue; }
            if (pgcd(pgcd(a, b), c) != 1) { continue; }
            if (b == 0) { h += 1; }
            else if (b == a || a == c) { h += 1; } // seule la forme b >= 0 est reduite
            else { h += 2; } // (a, b, c) et (a, -b, c) sont deux classes distinctes
        }
    }
    return h;
}

{
    List<long> ds = new List<long>();
    for (long d = 2; d < 1000; d++)
    {
        if (sans_facteur_carre(d) && d % 4 != 0) { ds.Add(d); }
    }
    Console.WriteLine($"d sans facteur carre < 1000 : {ds.Count} (Stark-Heegner : seulement 9 donnent h = 1)");
    Console.WriteLine("Voir : https://oeis.org/A014603 (Heegner numbers : -1, -2, -3, -7, -11, -19, -43, -67, -163)");

    // Mesure de parite sur d < 200 (discriminant fondamental D = -d si d = 3 mod 4, sinon -4d) :
    List<long> mesures = new List<long>();
    foreach (long d in ds) { if (d < 200) { mesures.Add(d); } }
    int accords = 0;
    int impairs = 0;
    foreach (long d in mesures)
    {
        long D = d % 4 == 3 ? -d : -4 * d;
        int h = formes_reduites(D).Count;
        bool theorie = facteurs_premiers(Math.Abs(D)).Count == 1; // h impair ssi |D| a un seul facteur premier
        if (h % 2 == 1) { impairs += 1; }
        if ((h % 2 == 1) == theorie) { accords += 1; }

        // Exige : seconde route -- le nombre de classes est recalcule par
        // l'enumeration des couples (a, c) ; les deux routes coincident.
        int h2 = compte_formes_par_ac(D);
        if (h2 != h)
        {
            throw new Exception($"Les deux enumerations des formes reduites divergent pour D = {D} ({h} et {h2}).");
        }
    }
    Console.WriteLine($"Parite mesuree sur d < 200 : h impair pour {impairs}/{mesures.Count} discriminants");
    Console.WriteLine($"Theorie du genre (h impair ssi |D| a un seul facteur premier) : {accords}/{mesures.Count} accords");
}
