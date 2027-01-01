// Amorce du spécifieur — App-25b-Base-Motifs-RushHour (jumeau C#, BCL seule).
// Chaque bloc « Cellule N » rejoue une cellule de code du carnet source
// MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-Python.ipynb
// (cellules de code : 2, 4, 6, 8, 11, 14, 16, 18).
// BCL seule : ni #r, ni NuGet, ni pont Python, ni reseau, ni lecture de fichier.
#nullable enable
using System.Globalization;
using System.Diagnostics;
using System.Text;

Console.OutputEncoding = new UTF8Encoding(false);
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ============================================================ Cellule 2
// Modele commun : un vehicule, un glissement, un coup.

// Longueur d'un cote de la grille carree.
const int N = 6;

// Cases occupees par un vehicule horizontal ou vertical.
HashSet<(int, int)> Cases(Spec spec, int position)
{
    var cases = new HashSet<(int, int)>();
    for (int k = 0; k < spec.Longueur; k++)
    {
        cases.Add(spec.Orientation == "H" ? (spec.Fixe, position + k) : (position + k, spec.Fixe));
    }
    return cases;
}

// Cle canonique d'un etat : les positions, separees par une virgule.
string Cle(int[] etat) => string.Join(",", etat);

// Comparaison lexicographique de deux etats (ordre des tuples de la source).
int CompareEtat(int[] a, int[] b)
{
    for (int i = 0; i < a.Length; i++)
    {
        if (a[i] != b[i]) { return a[i].CompareTo(b[i]); }
    }
    return 0;
}

// Tous les glissements legaux, chacun de cout unitaire.
IEnumerable<int[]> Voisins(Spec[] specs, int[] etat)
{
    var occupees = new HashSet<(int, int)>[specs.Length];
    for (int i = 0; i < specs.Length; i++) { occupees[i] = Cases(specs[i], etat[i]); }
    for (int i = 0; i < specs.Length; i++)
    {
        // Le vehicule deplace ne doit pas etre considere comme un obstacle.
        var autres = new HashSet<(int, int)>();
        for (int j = 0; j < specs.Length; j++) { if (j != i) { autres.UnionWith(occupees[j]); } }
        for (int p = 0; p <= N - specs[i].Longueur; p++)
        {
            if (p == etat[i]) { continue; }
            int pas = p > etat[i] ? 1 : -1;
            // Tester chaque position intermediaire interdit de traverser un vehicule.
            bool libre = true;
            for (int q = etat[i] + pas; q != p + pas; q += pas)
            {
                if (Cases(specs[i], q).Overlaps(autres)) { libre = false; break; }
            }
            if (!libre) { continue; }
            var cible = (int[])etat.Clone();
            cible[i] = p;
            yield return cible;
        }
    }
}

// La voiture rouge atteint le bord droit ; elle ne quitte pas la grille.
bool But(Spec[] specs, int[] etat) => etat[0] + specs[0].Longueur == N;

// Parcourir les positions accessibles evite d'enumerer des placements illegaux.
Dictionary<string, int[]> Composante(Spec[] specs, int[] depart)
{
    var vus = new Dictionary<string, int[]>();
    var file = new Queue<int[]>();
    vus[Cle(depart)] = depart;
    file.Enqueue(depart);
    while (file.Count > 0)
    {
        int[] etat = file.Dequeue();
        foreach (int[] voisin in Voisins(specs, etat))
        {
            string c = Cle(voisin);
            if (!vus.ContainsKey(c)) { vus[c] = voisin; file.Enqueue(voisin); }
        }
    }
    return vus;
}

// Duree en secondes, lue sur le compteur de performance de la machine.
double Chrono(long debut) => (Stopwatch.GetTimestamp() - debut) / (double)Stopwatch.Frequency;

// Distance optimale vers le but le plus proche, par un BFS en largeur (seconde route).
int? OptimumParBfs(Spec[] specs, int[] depart)
{
    var vus = new Dictionary<string, int>();
    var file = new Queue<(int[] etat, int d)>();
    vus[Cle(depart)] = 0;
    file.Enqueue((depart, 0));
    while (file.Count > 0)
    {
        (int[] etat, int d) = file.Dequeue();
        if (But(specs, etat)) { return d; }
        foreach (int[] voisin in Voisins(specs, etat))
        {
            string c = Cle(voisin);
            if (!vus.ContainsKey(c)) { vus[c] = d + 1; file.Enqueue((voisin, d + 1)); }
        }
    }
    return null;
}

// Controle structurel d'une table de distances : tout etat non but a la distance d
// possede un voisin a la distance d-1 (propriete que le BFS multi-source garantit).
void VerifieTable(Spec[] specs, Dictionary<string, int> distance, Dictionary<string, int[]> etats, string nom)
{
    foreach (KeyValuePair<string, int[]> kv in etats)
    {
        if (!distance.ContainsKey(kv.Key)) { continue; }
        int d = distance[kv.Key];
        if (But(specs, kv.Value))
        {
            if (d != 0) { throw new Exception($"Table {nom} : un but est a la distance {d}."); }
            continue;
        }
        bool descend = false;
        foreach (int[] voisin in Voisins(specs, kv.Value))
        {
            if (distance.TryGetValue(Cle(voisin), out int dv) && dv == d - 1) { descend = true; break; }
        }
        if (!descend) { throw new Exception($"Table {nom} : aucun voisin a la distance {d - 1} pour l'etat {kv.Key}."); }
    }
}

// Le vehicule horizontal de la ligne 4 gene le premier bloqueur vertical.
Spec[] specs =
{
    new Spec("H", 2, 2), new Spec("V", 2, 3), new Spec("V", 4, 2),
    new Spec("H", 4, 2), new Spec("H", 0, 2),
};
// L'etat : le couple .NET garde la forme (0, 0, 1, 1, 3), le tableau sert aux algorithmes.
var depart = (0, 0, 1, 1, 3);
int[] departP = { 0, 0, 1, 1, 3 };

// La somme des longueurs vaut 11 : moins de cases distinctes signale un chevauchement.
{
    int sommeLongueurs = specs.Sum(s => s.Longueur);
    int casesDistinctes = new HashSet<(int, int)>(
        specs.SelectMany((s, i) => Cases(s, departP[i]))).Count;
    // Exige : la somme des longueurs et le compte des cases distinctes coincident.
    if (sommeLongueurs != 11 || casesDistinctes != sommeLongueurs)
    {
        throw new Exception("Le nombre de cases distinctes differe de la somme des longueurs.");
    }
}
Console.WriteLine($"Véhicules : {specs.Length} | positions initiales : {depart}");

// ============================================================ Cellule 4
// Distance exacte dans le probleme relache.

// BFS multi-source sur les buts de la composante de depart.
(Dictionary<string, int> distance, int nombreEtats) DistancesAuxButs(Spec[] specs, int[] depart)
{
    Dictionary<string, int[]> etats = Composante(specs, depart);
    // Tous les buts sont sources : le BFS trouve le but le plus proche.
    var buts = new List<int[]>();
    foreach (int[] e in etats.Values) { if (But(specs, e)) { buts.Add(e); } }
    buts.Sort(CompareEtat);
    var distance = new Dictionary<string, int>();
    var file = new Queue<int[]>();
    foreach (int[] b in buts) { distance[Cle(b)] = 0; file.Enqueue(b); }
    while (file.Count > 0)
    {
        int[] etat = file.Dequeue();
        foreach (int[] voisin in Voisins(specs, etat))
        {
            // Les coups sont reversibles et de cout un : premiere visite optimale.
            string c = Cle(voisin);
            if (!distance.ContainsKey(c)) { distance[c] = distance[Cle(etat)] + 1; file.Enqueue(voisin); }
        }
    }
    return (distance, etats.Count);
}

// Table de distances du probleme relache, et projection vers elle.
(Dictionary<string, int> table, Func<int[], int[]> projection, int taille, double duree) ConstruireMotif(Spec[] specs, int[] depart, int[] indices)
{
    // Le vehicule cible doit rester dans le probleme relache, en premiere place.
    if (indices[0] != 0 || indices.Distinct().Count() != indices.Length)
    {
        throw new Exception("Le motif doit garder le vehicule cible en premiere place, sans doublon.");
    }
    Spec[] abstrait = indices.Select(i => specs[i]).ToArray();
    // La cle conserve les positions des seuls vehicules selectionnes.
    Func<int[], int[]> projection = e => indices.Select(i => e[i]).ToArray();
    long debut = Stopwatch.GetTimestamp();
    (Dictionary<string, int> table, int taille) = DistancesAuxButs(abstrait, projection(depart));
    double duree = Chrono(debut);
    return (table, projection, taille, duree);
}

var indices = (0, 1, 2, 3);
int[] indicesP = { indices.Item1, indices.Item2, indices.Item3, indices.Item4 };
(Dictionary<string, int> table, Func<int[], int[]> projeter, int taille, double tempsConstruction) = ConstruireMotif(specs, departP, indicesP);

{
    // Exige : la table abstraite couvre exactement la composante abstraite, et la
    // distance du depart abstrait vers le but le plus proche se retrouve par une
    // seconde route : un BFS en largeur mene depuis ce depart abstrait.
    if (table.Count != taille) { throw new Exception("La table de distances ne couvre pas la composante abstraite."); }
    Spec[] abstrait = indicesP.Select(i => specs[i]).ToArray();
    int? optimumAbstrait = OptimumParBfs(abstrait, projeter(departP));
    if (optimumAbstrait == null || table[Cle(projeter(departP))] != optimumAbstrait.Value)
    {
        throw new Exception("Les deux routes de la distance abstraite divergent.");
    }
}
Console.WriteLine($"Motif {indices} : {table.Count} distances, {taille} états, "
    + $"construction {tempsConstruction.ToString("0.0000", CultureInfo.InvariantCulture)} s");

// ============================================================ Cellule 6
// Verifier la borne avant de comparer.

// Nombre de vehicules bloquant la sortie, plus la voiture rouge elle-meme.
int Bloqueurs(Spec[] specs, int[] etat)
{
    if (But(specs, etat)) { return 0; }
    int ligne = specs[0].Fixe;
    int fin = etat[0] + specs[0].Longueur;
    int compte = 1;
    for (int j = 1; j < specs.Length; j++)
    {
        bool bloque = Cases(specs[j], etat[j]).Any(c => c.Item1 == ligne && c.Item2 >= fin);
        if (bloque) { compte++; }
    }
    return compte;
}

Dictionary<string, int[]> etatsComplet = Composante(specs, departP);
(Dictionary<string, int> oracle, int nombreEtats) = DistancesAuxButs(specs, departP);
{
    // Verifier la couverture effective avant de conclure sur toute la composante.
    if (oracle.Count != nombreEtats || table.Count != taille)
    {
        throw new Exception("La couverture de l'oracle ou de la table est incomplete.");
    }
    foreach (string c in oracle.Keys)
    {
        if (!table.ContainsKey(Cle(projeter(etatsComplet[c]))))
        {
            throw new Exception("Un etat de l'oracle sort de la table du motif.");
        }
    }
    var violations = new List<string>();
    foreach (KeyValuePair<string, int> kv in oracle)
    {
        int[] e = etatsComplet[kv.Key];
        if (table[Cle(projeter(e))] > kv.Value || Bloqueurs(specs, e) > kv.Value)
        {
            violations.Add(kv.Key);
        }
    }
    if (oracle.Count == 0 || violations.Count != 0)
    {
        throw new Exception($"Les deux bornes sont violees sur {violations.Count} etats.");
    }
    // Exige : chaque etat non but de l'oracle a bien un voisin a la distance
    // precedente (propriete du BFS multi-source), verifiee etat par etat.
    VerifieTable(specs, oracle, etatsComplet, "oracle");
}
Console.WriteLine($"Composante : {nombreEtats} états ; états reliés à un but : {oracle.Count}");
Console.WriteLine($"Violations des deux bornes : 0");
Console.WriteLine($"Distance optimale du départ : {oracle[Cle(departP)]}");

// ============================================================ Cellule 8
// Meme probleme, trois recherches.

// Recherche A* : le tas ordonne par f=g+h, puis g et l'etat pour un departage deterministe.
(int? cout, int developpes, double temps) Recherche(Spec[] specs, int[] depart, Func<int[], int> h)
{
    long debut = Stopwatch.GetTimestamp();
    var comparateur = Comparer<(int, int, int[])>.Create((a, b) =>
    {
        if (a.Item1 != b.Item1) { return a.Item1.CompareTo(b.Item1); }
        if (a.Item2 != b.Item2) { return a.Item2.CompareTo(b.Item2); }
        return CompareEtat(a.Item3, b.Item3);
    });
    var file = new PriorityQueue<(int, int, int[]), (int, int, int[])>(comparateur);
    int h0 = h(depart);
    file.Enqueue((h0, 0, depart), (h0, 0, depart));
    var meilleur = new Dictionary<string, int>();
    meilleur[Cle(depart)] = 0;
    int developpes = 0;
    while (file.Count > 0)
    {
        (_, int g, int[] etat) = file.Dequeue();
        // Un meilleur chemin peut avoir ete ajoute apres cette entree du tas.
        if (g != meilleur[Cle(etat)]) { continue; }
        developpes++;
        if (But(specs, etat)) { return (g, developpes, Chrono(debut)); }
        foreach (int[] voisin in Voisins(specs, etat))
        {
            int cout = g + 1; // Un glissement entier vaut un coup.
            // Autoriser une nouvelle entree si elle ameliore le cout connu.
            if (!meilleur.TryGetValue(Cle(voisin), out int connu) || cout < connu)
            {
                meilleur[Cle(voisin)] = cout;
                int f = cout + h(voisin);
                file.Enqueue((f, cout, voisin), (f, cout, voisin));
            }
        }
    }
    return (null, developpes, Chrono(debut));
}

{
    // Un temoin deterministe par distance distincte, jusqu'a six difficultes.
    var clesTriees = new List<string>(etatsComplet.Keys);
    clesTriees.Sort((a, b) => CompareEtat(etatsComplet[a], etatsComplet[b]));
    var parDistance = new Dictionary<int, int[]>();
    foreach (string c in clesTriees) { if (!parDistance.ContainsKey(oracle[c])) { parDistance[oracle[c]] = etatsComplet[c]; } }
    var niveaux = parDistance.Keys.OrderBy(k => k).ToList();
    int pas = Math.Max(1, niveaux.Count / 6);
    var selection = new List<int[]>();
    for (int i = 0; i < niveaux.Count && selection.Count < 6; i += pas) { selection.Add(parDistance[niveaux[i]]); }

    foreach (int[] etat in selection)
    {
        // Les trois variantes parcourent exactement le meme graphe de deplacements.
        var variantes = new (string Nom, Func<int[], int> Heuristique)[]
        {
            ("Coût uniforme", e => 0),
            ("A* bloqueurs", e => Bloqueurs(specs, e)),
            ("A* motif", e => table[Cle(projeter(e))]),
        };
        foreach ((string nom, Func<int[], int> heuristique) in variantes)
        {
            (int? cout, int developpes, double temps) = Recherche(specs, etat, heuristique);
            if (cout == null || cout.Value != oracle[Cle(etat)])
            {
                throw new Exception($"La recherche {nom} ne retrouve pas l'optimum de l'oracle.");
            }
            // Exige : un BFS en largeur, qui ne se guide sur aucune heuristique,
            // retrouve le meme optimum que les trois variantes.
            int? optimumBfs = OptimumParBfs(specs, etat);
            if (optimumBfs == null || optimumBfs.Value != cout.Value)
            {
                throw new Exception($"Les deux routes de l'optimum divergent pour la recherche {nom}.");
            }
            // Une recherche isolee supporte tout le cout du pre-calcul du motif.
            double total = temps + (nom == "A* motif" ? tempsConstruction : 0.0);
            Console.WriteLine($"{nom.PadRight(13)} optimum={cout.Value.ToString(CultureInfo.InvariantCulture).PadLeft(2)} "
                + $"développés={developpes.ToString(CultureInfo.InvariantCulture).PadLeft(4)} "
                + $"recherche={temps.ToString("0.0000", CultureInfo.InvariantCulture)}s "
                + $"total isolé={total.ToString("0.0000", CultureInfo.InvariantCulture)}s");
        }
    }
}

// ============================================================ Cellule 11
// Une instance synthetique plus chargee.

// La premiere voiture est la cible ; les autres sont des obstacles de longueur 2.
Spec[] specsCharge =
{
    new Spec("H", 2, 2), new Spec("V", 0, 2), new Spec("V", 4, 2), new Spec("H", 4, 2),
    new Spec("V", 3, 2), new Spec("V", 2, 2), new Spec("H", 3, 2), new Spec("H", 0, 2),
    new Spec("H", 5, 2), new Spec("V", 3, 2), new Spec("H", 0, 2), new Spec("H", 5, 2), new Spec("V", 2, 2),
};
int[] departCharge = { 1, 2, 1, 0, 3, 3, 4, 3, 1, 1, 0, 3, 0 };

Dictionary<string, int[]> etatsCharge = Composante(specsCharge, departCharge);
(Dictionary<string, int> reference, int tailleCharge) = DistancesAuxButs(specsCharge, departCharge);
{
    // La somme des longueurs garantit l'absence de chevauchement initial.
    int sommeLongueurs = specsCharge.Sum(s => s.Longueur);
    int casesDistinctes = new HashSet<(int, int)>(
        specsCharge.SelectMany((s, i) => Cases(s, departCharge[i]))).Count;
    if (casesDistinctes != sommeLongueurs) { throw new Exception("La grille synthetique a un chevauchement initial."); }
    if (reference.Count != tailleCharge || reference[Cle(departCharge)] != 9)
    {
        throw new Exception("L'oracle de la grille synthetique est incoherent.");
    }
    // Exige : l'optimum de la grille synthetique se retrouve par une seconde route.
    int? optimumBfs = OptimumParBfs(specsCharge, departCharge);
    if (optimumBfs == null || optimumBfs.Value != reference[Cle(departCharge)])
    {
        throw new Exception("Les deux routes de l'optimum de la grille synthetique divergent.");
    }
}
Console.WriteLine($"Grille synthétique : {specsCharge.Length} véhicules, {tailleCharge} états, optimum {reference[Cle(departCharge)]} coups");

{
    foreach ((string nom, Func<int[], int> heuristique) in new (string, Func<int[], int>)[]
    {
        ("Coût uniforme", e => 0),
        ("A* bloqueurs", e => Bloqueurs(specsCharge, e)),
    })
    {
        (int? cout, int developpes, double temps) = Recherche(specsCharge, departCharge, heuristique);
        if (cout == null || cout.Value != reference[Cle(departCharge)])
        {
            throw new Exception($"La recherche {nom} ne retrouve pas l'optimum de la grille synthetique.");
        }
        Console.WriteLine($"{nom.PadRight(15)} optimum={cout.Value.ToString(CultureInfo.InvariantCulture)} "
            + $"développés={developpes.ToString(CultureInfo.InvariantCulture)} "
            + $"recherche={temps.ToString("0.000", CultureInfo.InvariantCulture)}s");
    }
}

// Les indices 2 et 9 sont les deux vehicules bloquant initialement la sortie.
void MesureMotifCharge(int[] indicesCharge, object affichage)
{
    (Dictionary<string, int> tableCharge, Func<int[], int[]> projection, int tailleMotif, double preparation) =
        ConstruireMotif(specsCharge, departCharge, indicesCharge);
    {
        // La projection doit etre couverte et borner le cout exact de chaque etat.
        foreach (KeyValuePair<string, int> kv in reference)
        {
            string p = Cle(projection(etatsCharge[kv.Key]));
            if (!tableCharge.ContainsKey(p)) { throw new Exception("Un etat de reference sort de la table du motif."); }
            if (tableCharge[p] > kv.Value) { throw new Exception("La borne du motif est violee."); }
        }
        // Exige : chaque etat non but de la table du motif a bien un voisin a la
        // distance precedente (propriete du BFS multi-source).
        var etatsAbstraits = new Dictionary<string, int[]>();
        foreach (int[] e in etatsCharge.Values) { etatsAbstraits[Cle(projection(e))] = projection(e); }
        VerifieTable(
            indicesCharge.Select(i => specsCharge[i]).ToArray(),
            tableCharge,
            etatsAbstraits,
            "motif");
    }
    (int? cout, int developpes, double temps) = Recherche(specsCharge, departCharge, e => tableCharge[Cle(projection(e))]);
    if (cout == null || cout.Value != reference[Cle(departCharge)])
    {
        throw new Exception("La recherche avec motif ne retrouve pas l'optimum de la grille synthetique.");
    }
    Console.WriteLine($"Motif {affichage} états={tailleMotif} borne={tableCharge[Cle(projection(departCharge))]} "
        + $"préparation={preparation.ToString("0.000", CultureInfo.InvariantCulture)}s "
        + $"développés={developpes.ToString(CultureInfo.InvariantCulture)} "
        + $"recherche={temps.ToString("0.000", CultureInfo.InvariantCulture)}s "
        + $"total isolé={(preparation + temps).ToString("0.000", CultureInfo.InvariantCulture)}s");
}

{
    var motifA = (0, 2, 9);
    MesureMotifCharge(new[] { motifA.Item1, motifA.Item2, motifA.Item3 }, motifA);
    var motifB = (0, 2, 9, 1, 4, 7);
    MesureMotifCharge(new[] { motifB.Item1, motifB.Item2, motifB.Item3, motifB.Item4, motifB.Item5, motifB.Item6 }, motifB);
    var motifC = (0, 2, 9, 1, 6, 7);
    MesureMotifCharge(new[] { motifC.Item1, motifC.Item2, motifC.Item3, motifC.Item4, motifC.Item5, motifC.Item6 }, motifC);
}

// ============================================================ Cellule 14
// Exercice 1 : Agrandir le motif.
// TODO etudiant : construire et verifier le motif complet.
object? motif_complet = null;
Console.WriteLine($"Motif complet : exercice à compléter {(motif_complet is null ? "null" : motif_complet.ToString())}");

// ============================================================ Cellule 16
// Exercice 2 : Amortissement.
// TODO etudiant : cumuler les temps et tester l'amortissement.
int? seuil_amortissement = null;
Console.WriteLine($"Seuil d’amortissement : exercice à compléter {(seuil_amortissement is null ? "null" : seuil_amortissement.ToString())}");

// ============================================================ Cellule 18
// Exercice 3 : Portee de la table.
// TODO etudiant : changer le puzzle et refaire les verifications.
object? nouveau_puzzle = null;
Console.WriteLine($"Nouveau puzzle : exercice à compléter {(nouveau_puzzle is null ? "null" : nouveau_puzzle.ToString())}");

// Type de specification d'un vehicule : orientation, ligne ou colonne fixe, longueur.
readonly record struct Spec(string Orientation, int Fixe, int Longueur);
