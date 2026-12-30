// Amorce du spécifieur — SERRE-25 (lot C# · vllm n°36)
// Exécutée une fois sous `.net-csharp` par le spécifieur, avant que la page parte au codeur.
using Microsoft.DotNet.Interactive;
using Microsoft.DotNet.Interactive.Formatting;

// Types centraux du jumeau C# : la permutation (tableau d'entiers, à égalité par valeur —
// convention mesurée des jumeaux C# de la série) et le type de restitution de la figure.
sealed record Permutation(int[] Valeurs) : IEquatable<Permutation>
{
    public bool Equals(Permutation autre) => Valeurs.SequenceEqual(autre.Valeurs);
    public override int GetHashCode()
    {
        var h = new System.HashCode();
        foreach (int v in Valeurs) h.Add(v);
        return h.ToHashCode();
    }
    public override string ToString() => "(" + string.Join(", ", Valeurs) + ")";
}
record PlotSvg(string Content);

Formatter.Register<PlotSvg>((v, w) => w.Write(v.Content), "image/svg+xml");
Formatter.SetPreferredMimeTypesFor(typeof(PlotSvg), "image/svg+xml");

Console.WriteLine(new Permutation(new int[] { 1, 0, 2 }));
Console.WriteLine(new Permutation(new int[] { 1, 0, 2 }).Equals(new Permutation(new int[] { 1, 0, 2 })));
