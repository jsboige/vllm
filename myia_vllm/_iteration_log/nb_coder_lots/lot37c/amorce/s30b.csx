// Amorce du spécifieur — SERRE-30b (lot C# · vllm n°37)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using System.Collections.Generic;

// Types centraux du jumeau C# : la table des dénombrements (la source construit ses tables
// comme des listes `dp = [0] * (nmax + 1)` ; `long` suffit sur la fenêtre `n <= 60` de la source)
// et les coefficients de la série de gauche (`lhs_series`).
record TablePartitions(long[] Valeurs);
record SerieGauche(long[] Coefficients);

// Premier appel : la table des partitions espacées pour n = 0..8, celle que la source affiche
// dans son premier contrôle (valeur MESURÉE sur la source).
var t = new TablePartitions(new long[] { 1, 1, 1, 1, 2, 2, 3, 3, 4 });
Console.WriteLine($"table = {string.Join(", ", t.Valeurs)}");

// La source mémoïse la récurrence `rec(rem, maxp)` avec `@lru_cache` : le jumeau C# tient la
// même table explicitement (jamais un attribut .NET).
var memo = new Dictionary<(long, long), long> { [(0L, 0L)] = 1L };
Console.WriteLine($"memo(0,0) = {memo[(0L, 0L)]}");
