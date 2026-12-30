// Amorce du spécifieur — SERRE-30 (lot C# · vllm n°37)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;

// Types centraux du jumeau C# : la table des valeurs de la fonction de partition (la source
// la construit comme une liste `p = [0] * (n + 1)` ; `long` suffit : p(200) vaut 3 972 999 029 388)
// et le type de restitution de la figure (SVG écrit à la main).
record TablePartitions(long[] Valeurs);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var t = new TablePartitions(new long[] { 1, 1, 2, 3, 5, 7 });
Console.WriteLine(string.Join(" | ", t.Valeurs.Select((v, i) => $"p({i})={v}")));
