// Amorce du spécifieur — SERRE-26 (lot C# · vllm n°36)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;
using System.Numerics;

// Types centraux du jumeau C# : la fraction exacte (la source utilise `fractions.Fraction`
// pour la densité cumulée des exclus) et le type de restitution de la figure.
record Rat(BigInteger Num, BigInteger Den);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var d = new Rat(BigInteger.One, 3);
Console.WriteLine($"{d.Num}/{d.Den}");
