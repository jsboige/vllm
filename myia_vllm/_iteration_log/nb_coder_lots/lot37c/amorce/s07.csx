// Amorce du spécifieur — SERRE-07 (lot C# · vllm n°37)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;
using System.Numerics;

// Types centraux du jumeau C# : la fraction exacte (nombres de Bernoulli : la source utilise
// `fractions.Fraction`) et le type de restitution de la figure (SVG écrit à la main).
record Rat(BigInteger Num, BigInteger Den);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var b4 = new Rat(-1, 30);
Console.WriteLine($"{b4.Num}/{b4.Den}");
