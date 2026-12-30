// Amorce du spécifieur — SERRE-09 (lot C# · vllm n°36)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;

// Types centraux du jumeau C# : la valeur de tau (entier signé ; la source affiche
// `tau(103) = -225755128648`, donc `long`) et le type de restitution de la figure.
record Tau(long Valeur);
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

var tau = new Tau(-225755128648L);
Console.WriteLine(tau);
Console.WriteLine(tau.Valeur.ToString(System.Globalization.CultureInfo.InvariantCulture));
