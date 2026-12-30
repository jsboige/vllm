// Amorce du spécifieur — SERRE-16 (lot C# · vllm n°37)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;
using System.Globalization;
using System.Numerics;

// Types centraux du jumeau C# : le caractère de Dirichlet (une valeur complexe par classe
// inversible — la source utilise un dictionnaire `a -> complex`) et le type de restitution
// de la figure (SVG écrit à la main).
record Caractere(SortedDictionary<long, Complex> Valeurs);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var chi = new Caractere(new SortedDictionary<long, Complex> { [1] = Complex.One, [4] = -Complex.One });
Console.WriteLine(chi.Valeurs[4].Real.ToString("+0;-0", CultureInfo.InvariantCulture));
Console.WriteLine(chi.Valeurs[1].Real.ToString("+0.0;-0.0", CultureInfo.InvariantCulture));
