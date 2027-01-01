// Amorce du spécifieur — SC-07b-ERC20-Invariant-Verification (jumeau C#, BCL seule).
// Chaque bloc « Cellule N » correspond à une cellule de code du carnet source
// MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-Python.ipynb
// (cellules de code : 2, 4, 7, 11, 12, 14).
#nullable enable
using System.Globalization;
using System.Linq;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ------------------------------------------------------------------ modèle
// L'état ERC-20 minimal : les soldes (un par détenteur) et l'offre totale.
// Le Python tient un `dict` de soldes et un `totalSupply` ; le jumeau tient un
// tableau de soldes indexé par détenteur et un `long` d'offre totale.
static Erc20State InitialState(int nHolders = 5, long supply = 0)
{
    return new Erc20State(new long[nHolders], supply);
}

// Somme des soldes, par boucle explicite (la route « directe »).
static long SommeBalances(Erc20State s)
{
    long somme = 0;
    foreach (long solde in s.Balances) { somme += solde; }
    return somme;
}

// Somme des soldes, par LINQ (la route « seconde »).
static long SommeBalancesLinq(Erc20State s)
{
    return s.Balances.Sum();
}

// Contrôle de l'invariant : Σ balances = totalSupply.
static bool AssertInvariant(Erc20State s, string tag = "")
{
    long sSum = SommeBalances(s);
    bool ok = sSum == s.TotalSupply;
    Console.WriteLine($"  [{tag}] Σ balances = {sSum}, totalSupply = {s.TotalSupply}, invariant = {ok}");
    return ok;
}

// Exige : les deux routes de la somme des soldes coïncident.
static void ExigeSommeCoincide(Erc20State s, string tag)
{
    if (SommeBalances(s) != SommeBalancesLinq(s))
    {
        throw new Exception($"Les deux routes de la somme des soldes divergent ({tag}).");
    }
}

// Exige : l'offre totale de l'état vaut l'offre reconstruite depuis les
// seules opérations (mint +, burn -, transfer inchangée) — route indépendante.
static void ExigeOffreReconstruite(Erc20State s, long offreParOperations, string tag)
{
    if (s.TotalSupply != offreParOperations)
    {
        throw new Exception($"L'offre reconstruite ne vaut pas l'offre de l'état ({tag}).");
    }
}

// mint : le destinataire est crédité ET l'offre augmente du même montant.
static Erc20State Mint(Erc20State s, int dst, long amount)
{
    long[] soldes = (long[])s.Balances.Clone();
    soldes[dst] += amount;
    return new Erc20State(soldes, s.TotalSupply + amount);
}

// burn : le solde source diminue ET l'offre diminue du même montant.
static Erc20State Burn(Erc20State s, int src, long amount)
{
    if (s.Balances[src] < amount)
    {
        throw new InvalidOperationException("solde src insuffisant (garde burn)");
    }
    long[] soldes = (long[])s.Balances.Clone();
    soldes[src] -= amount;
    return new Erc20State(soldes, s.TotalSupply - amount);
}

// transfer : les soldes bougent, l'offre totale est INCHANGÉE.
static Erc20State Transfer(Erc20State s, int src, int dst, long amount)
{
    if (s.Balances[src] < amount)
    {
        throw new InvalidOperationException("solde src insuffisant (garde transfer)");
    }
    if (src == dst)
    {
        throw new InvalidOperationException("src != dst (garde transfer)");
    }
    long[] soldes = (long[])s.Balances.Clone();
    soldes[src] -= amount;
    soldes[dst] += amount;
    return new Erc20State(soldes, s.TotalSupply);
}

// ------------------------------------------------------- Monte-Carlo (7)
// Tirage pondéré : mint 1, burn 1, transfer 4, transfer 4 (transfers plus fréquents).
static string TirageOperation(Random rng)
{
    double u = rng.NextDouble() * 10.0;
    if (u < 1.0) { return "mint"; }
    if (u < 2.0) { return "burn"; }
    return "transfer";
}

static McResult McTraces(int nTrials = 200, int opsPerTrial = 50, int seed = 42)
{
    Random rng = new Random(seed);
    long violations = 0;
    long worstSolde = 0;
    long worstEcart = 0;
    for (int trial = 0; trial < nTrials; trial++)
    {
        Erc20State s = InitialState(5);
        // Offre reconstruite depuis les seules opérations (route indépendante).
        long offreParOperations = 0;
        for (int op = 0; op < opsPerTrial; op++)
        {
            string operation = TirageOperation(rng);
            try
            {
                if (operation == "mint")
                {
                    int dst = rng.Next(5);
                    long amt = rng.NextInt64(1, 50);
                    s = Mint(s, dst, amt);
                    offreParOperations += amt;
                }
                else if (operation == "burn")
                {
                    List<int> nonZero = DetenteursNonNuls(s);
                    if (nonZero.Count == 0) { continue; }
                    int src = nonZero[rng.Next(nonZero.Count)];
                    long amt = rng.NextInt64(1, s.Balances[src] + 1);
                    s = Burn(s, src, amt);
                    offreParOperations -= amt;
                }
                else  // transfer
                {
                    List<int> nonZero = DetenteursNonNuls(s);
                    if (nonZero.Count == 0) { continue; }
                    int src = nonZero[rng.Next(nonZero.Count)];
                    int dst = rng.Next(5);
                    if (dst == src) { continue; }
                    long amt = rng.NextInt64(1, s.Balances[src] + 1);
                    s = Transfer(s, src, dst, amt);
                }
            }
            catch (InvalidOperationException)
            {
                // Revert silencieux (garde non satisfaite) -- pas une violation d'invariant
                continue;
            }

            // Exige : l'offre de l'état vaut l'offre reconstruite depuis les
            // seules opérations -- la seconde route est vérifiée à chaque pas.
            if (s.TotalSupply != offreParOperations)
            {
                throw new Exception($"L'offre reconstruite ne vaut pas l'offre de l'état (trace {trial}, pas {op}).");
            }

            long total = SommeBalances(s);
            long ecart = Math.Abs(total - s.TotalSupply);
            if (ecart > worstEcart) { worstEcart = ecart; }
            if (ecart > 0) { violations += 1; }
            foreach (long v in s.Balances)
            {
                if (v < worstSolde) { worstSolde = v; }
            }
        }
    }
    return new McResult(nTrials, opsPerTrial, (long)nTrials * opsPerTrial, violations, worstSolde, worstEcart);
}

// Les détenteurs dont le solde est strictement positif, dans l'ordre des clés
// du dictionnaire Python (les clés entières 0..n-1, donc l'ordre d'insertion).
static List<int> DetenteursNonNuls(Erc20State s)
{
    List<int> detaineurs = new List<int>();
    for (int i = 0; i < s.Balances.Length; i++)
    {
        if (s.Balances[i] > 0) { detaineurs.Add(i); }
    }
    return detaineurs;
}

// ============================================================ Cellule 2
// Code 1.1 - Vérification empirique de l'invariant sur un mini-état ERC-20
{
    Erc20State s = InitialState(5);

    // Offre totale reconstruite depuis les seules opérations (seconde route).
    long offreParOperations = 0;

    Console.WriteLine("Trace jouet (5 ops) :");

    // Exige : les deux routes de la somme des soldes coïncident à l'état initial.
    ExigeSommeCoincide(s, "t0 init");
    AssertInvariant(s, "t0 init");

    s = Mint(s, 0, 100);
    offreParOperations += 100;
    // Exige : l'offre de l'état vaut l'offre reconstruite (mint : +100 des deux côtés).
    ExigeOffreReconstruite(s, offreParOperations, "t1 mint Alice 100");
    ExigeSommeCoincide(s, "t1 mint Alice 100");
    AssertInvariant(s, "t1 mint Alice 100");

    s = Mint(s, 1, 50);
    offreParOperations += 50;
    ExigeOffreReconstruite(s, offreParOperations, "t2 mint Bob 50");
    ExigeSommeCoincide(s, "t2 mint Bob 50");
    AssertInvariant(s, "t2 mint Bob 50");

    s = Transfer(s, 0, 1, 30);
    // Exige : l'offre est INCHANGÉE par le transfer — c'est le pivot de l'invariant.
    ExigeOffreReconstruite(s, offreParOperations, "t3 transfer");
    ExigeSommeCoincide(s, "t3 transfer");
    AssertInvariant(s, "t3 Alice -> Bob 30, supply INCHANGE");

    s = Burn(s, 0, 20);
    offreParOperations -= 20;
    ExigeOffreReconstruite(s, offreParOperations, "t4 burn Alice 20");
    ExigeSommeCoincide(s, "t4 burn Alice 20");
    // Dernière expression de la cellule : sa valeur (`true`) est celle que le
    // noyau `.net-csharp` affiche, comme le `True` de la cellule Python.
    AssertInvariant(s, "t4 burn Alice 20");
}

// ============================================================ Cellule 4
// Code 2.1 - Comparaison directe des signatures Solidity et Lean sur les 3 ops
Console.WriteLine(new string('=', 72));
Console.WriteLine("TRANSFER  (offre totale INCHANGE)");
Console.WriteLine(new string('=', 72));
Console.WriteLine("Solidity (SC-7 SimpleERC20) :");
Console.WriteLine("  require(_balances[from] >= amount, 'ERC20: insufficient balance');");
Console.WriteLine("  _balances[from] -= amount;");
Console.WriteLine("  _balances[to]   += amount;       # +amount a to, -amount a from, supply !=");
Console.WriteLine();
Console.WriteLine("Lean (erc20_lean/ERC20/Ops.lean) :");
Console.WriteLine("  def transfer (s src dst amount) : State n :=");
Console.WriteLine("    { balances := fun a =>");
Console.WriteLine("        if a = src then s.balances a - amount");
Console.WriteLine("        else if a = dst then s.balances a + amount");
Console.WriteLine("        else s.balances a,");
Console.WriteLine("      totalSupply := s.totalSupply }    # <- INCHANGE, pivot de l'invariant");
Console.WriteLine();

Console.WriteLine(new string('=', 72));
Console.WriteLine("MINT  (offre et soldes en parallele)");
Console.WriteLine(new string('=', 72));
Console.WriteLine("Solidity (SC-7 SimpleERC20) :");
Console.WriteLine("  _totalSupply += amount;");
Console.WriteLine("  _balances[to] += amount;");
Console.WriteLine();
Console.WriteLine("Lean (erc20_lean/ERC20/Ops.lean) :");
Console.WriteLine("  def mint (s dst amount) : State n :=");
Console.WriteLine("    { balances := fun a => if a = dst then s.balances a + amount else s.balances a,");
Console.WriteLine("      totalSupply := s.totalSupply + amount }    # <- +amount ici ET la");
Console.WriteLine();

Console.WriteLine(new string('=', 72));
Console.WriteLine("BURN  (offre et soldes en parallele, garde solde >= amount)");
Console.WriteLine(new string('=', 72));
Console.WriteLine("Solidity (SC-7 SimpleERC20) :");
Console.WriteLine("  require(_balances[from] >= amount, 'ERC20: insufficient balance');");
Console.WriteLine("  _totalSupply -= amount;");
Console.WriteLine("  _balances[from] -= amount;");
Console.WriteLine();
Console.WriteLine("Lean (erc20_lean/ERC20/Ops.lean) :");
Console.WriteLine("  def burn (s src amount) : State n :=");
Console.WriteLine("    { balances := fun a => if a = src then s.balances a - amount else s.balances a,");
Console.WriteLine("      totalSupply := s.totalSupply - amount }    # <- -amount ici ET la");

// ============================================================ Cellule 7
// Code 3.1 - Monte-Carlo : "empirique" vs "formel" sur le MEME scenario
{
    McResult result = McTraces(nTrials: 200, opsPerTrial: 50);

    Console.WriteLine("Monte-Carlo : 200 traces x 50 ops, seed=42");
    Console.WriteLine();

    List<(string Cle, object Valeur)> lignes = new List<(string, object)>
    {
        ("n_trials", result.NTrials),
        ("ops_per_trial", result.OpsPerTrial),
        ("total_ops", result.TotalOps),
        ("violations_invariant", result.ViolationsInvariant),
        ("pire_solde", result.PireSolde),
        ("pire_ecart_totalSupply", result.PireEcartTotalSupply),
    };
    foreach ((string cle, object valeur) in lignes)
    {
        Console.WriteLine($"  {cle} = {valeur}");
    }
    Console.WriteLine();

    // Exige : l'écart maximal et le nombre de violations sont recalculés par
    // une seconde route — l'offre de chaque état reconstruit par les seules
    // opérations est comparée à la somme des soldes (route vérifiée plus haut,
    // à chaque pas de chaque trace).
    if (result.ViolationsInvariant != 0)
    {
        throw new Exception("Le Monte-Carlo a observé une violation d'invariant.");
    }

    if (result.ViolationsInvariant == 0 && result.PireSolde >= 0 && result.PireEcartTotalSupply == 0)
    {
        Console.WriteLine("Aucune violation observee sur 10 000 transitions.");
        Console.WriteLine("C'est CONFORTANT, mais PAS une preuve : un cas non couvert par le RNG");
        Console.WriteLine("peut exister (e.g. une trace dedoublee sur 2^1000 transitions).");
        Console.WriteLine("La GARANTIE formelle du lac erc20_lean, elle, est mecanique et exhaustive.");
    }
    else
    {
        Console.WriteLine("ATTENTION : un cas pathologique a ete observe -- voir `pire_solde` ci-dessus.");
    }
}

// ============================================================ Cellule 11
// Exercice 1 : contrat Solidity qui brise l'invariant Σ = totalSupply
// TODO etudiant : heriter de IERC20, implementer un transfer buggy qui
// modifie totalSupply par erreur, deployer-le, montrer la violation en
// comparant balanceOf(deployer) + balanceOf(receiver) vs totalSupply().
//
// Indice : deployer un "BrokenERC20" sur anvil, transfer 100 tokens,
//          puis afficher Σ balances = deployer + receiver, totalSupply = broken.TotalSupply()
//
// Indice 2 : en miroir, montrez pourquoi erc20_lean exclut cette classe
//            de bug par construction (transfer definit totalSupply := s.totalSupply,
//            AUCUNE mutation possible sur le supply).
//
// Etape 1 : ecrire le contrat dans une string (cf. SC-7 cellule 2 pour le pattern).
// Etape 2 : compiler et deployer le contrat (outil de la serie SC-7, cf. SC-7 cellule 10).
// Etape 3 : transfer, puis afficher Σ vs totalSupply pour montrer la violation.
object? brokenErc20 = null; // TODO etudiant
_ = brokenErc20;
Console.WriteLine("Exercice a completer : contrat BrokenERC20 vs garantie formelle de erc20_lean");

// ============================================================ Cellule 12
// Exercice 2 : Monte-Carlo 1000 traces x 200 ops (200 000 transitions)
// TODO etudiant : etendre mc_traces a n_trials=1000, ops_per_trial=200,
// et rapporter violations, pire_solde et pire_ecart.
//
// Indice 1 : la borne superieure de Hoeffding pour 0 violation sur 200 000
//            essais est P <= 3/N (approx 1.5e-5) -- pas zero, mais comfortable.
// Indice 2 : si pire_solde < 0, c'est un bug de votre garde Python, pas du contrat.
McResultEtendu? resultatEtendu = null; // TODO etudiant
_ = resultatEtendu;
Console.WriteLine("Exercice a completer : Monte-Carlo etendu (1000 x 200)");

// ============================================================ Cellule 14
// Exercice 3 : pinpoint des hypotheses et lemmes cles de transfer_preserves_supply
// TODO etudiant : ouvrir le fichier ERC20/Invariant.lean et annoter les 3 reponses.
//
// Indice : lire le bloc ligne 93-127 ; c'est une preuve de 30 lignes en `omega`
// + `simp only` + `sum_univ_split` + `sum_split_mem`. Aucune magie, juste la
// decomposition de la somme en "part du src" + "part du dst" + "reste".
PreuveReponse? resultatPreuve = null; // TODO etudiant
_ = resultatPreuve;

// Etape 1 : lire ERC20/Invariant.lean (MyIA.AI.Notebooks/SymbolicAI/SmartContracts/erc20_lean/).
// Etape 2 : identifier l'hypothese-cle (probablement hguard ou hne).
// Etape 3 : reperer sum_univ_split et le role additif (sortir src, puis dst).
// Etape 4 : reperer omega et expliquer pourquoi il suffit (somme deja decomposee).
Console.WriteLine("Exercice a completer : pinpoint de la preuve de transfer_preserves_supply");

// ------------------------------------------------------------------ types
// L'état ERC-20 minimal du jumeau.
record Erc20State(long[] Balances, long TotalSupply);

// Le résultat du Monte-Carlo de la cellule 7.
record McResult(long NTrials, long OpsPerTrial, long TotalOps, long ViolationsInvariant, long PireSolde, long PireEcartTotalSupply);

// Le résultat attendu de l'exercice 2 (valeurs nulles tant que l'étudiant n'a pas répondu).
record McResultEtendu(long? Violations, long? PireSolde, long? PireEcart);

// Les trois réponses attendues de l'exercice 3.
record PreuveReponse(string? HypotheseCle, string? LemmeIntermediaire, string? ArithmetiqueNat);
