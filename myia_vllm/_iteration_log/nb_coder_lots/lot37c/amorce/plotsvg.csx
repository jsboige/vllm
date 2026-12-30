// Sonde du pattern de restitution (lot C# · vllm n°37) — exécutée une fois sous `.net-csharp`.
// Vérifie que le type `PlotSvg` est bien restitué en `image/svg+xml` sur ce siège.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;

record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

display(new PlotSvg("<svg xmlns='http://www.w3.org/2000/svg' width='40' height='10'><rect width='40' height='10' fill='#4477aa'/></svg>"));
Console.WriteLine("svg affiche");
