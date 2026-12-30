// Amorce du spécifieur — SERRE-27 (lot C# · vllm n°37)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;
using System.Numerics;

// Types centraux du jumeau C# : une solution (x, y) de l'équation de Pell — en `BigInteger`,
// parce que la troisième puissance de l'unité fondamentale de d = 61 a 29 chiffres dans la
// source — et le type de restitution de la figure (SVG écrit à la main).
record Solution(BigInteger X, BigInteger Y);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

// L'identité de Brahmagupta-Fibonacci, celle de la fonction `composer` de la source.
static Solution Composer(Solution s1, Solution s2, BigInteger d) =>
    new(s1.X * s2.X + d * s1.Y * s2.Y, s1.X * s2.Y + s2.X * s1.Y);

var u = new Solution(3, 2);
Console.WriteLine($"({u.X}, {u.Y})");

// L'unité fondamentale de d = 61 (source : « unite^1 », 10 chiffres), composée avec elle-même,
// puis avec elle encore : les deux lignes que la source affiche pour « unite^2 » et « unite^3 ».
var epsilon = new Solution(1766319049, 226153980);
var e2 = Composer(epsilon, epsilon, 61);
var e3 = Composer(e2, epsilon, 61);
Console.WriteLine($"unite^2 : {e2.X} + {e2.Y} sqrt61   ({e2.X.ToString().Length} chiffres)");
Console.WriteLine($"unite^3 : {e3.X} + {e3.Y} sqrt61   ({e3.X.ToString().Length} chiffres)");
