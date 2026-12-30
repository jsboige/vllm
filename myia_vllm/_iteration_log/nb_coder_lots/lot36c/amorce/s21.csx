// Amorce du spécifieur — SERRE-21 (lot C# · vllm n°36)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;
using System.Numerics;

// Types centraux du jumeau C# : la fraction exacte (la source utilise `fractions.Fraction`
// pour les coefficients des q-développements), le polynôme à coefficients entiers
// (matrice de Hecke) et le type de restitution de la figure.
record Rat(BigInteger Num, BigInteger Den);
record Poly(long[] Coefficients);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var q = new Poly(new long[] { 1, 0, -1 });
Console.WriteLine($"q = [{string.Join(", ", q.Coefficients)}]");
