// Amorce du spécifieur — Audio-06-3-Diffusion-Comparison-A-vs-B (jumeau C#, BCL seule).
// La source n'a QU'UNE cellule de code : la cellule 8 (dictionnaire `data` + tableau comparatif).
// Les 16 autres cellules sont du markdown (aucune cellule d'exercice de code, aucun stub).
#nullable enable
using System.Collections.Generic;
using System.Globalization;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ------------------------------------------------------------------ formes
// `{texte:38}` de Python : texte aligne a gauche sur `largeur` caracteres.
static string FormeTexte(string texte, int largeur) => texte.PadRight(largeur);

// `{valeur:22.22}` de Python sur une chaine : troncature a 22 caracteres, puis completion a 22.
static string FormeCellule(string texte)
{
    const int largeur = 22;
    string coupe = texte.Length > largeur ? texte.Substring(0, largeur) : texte;
    return coupe.PadRight(largeur);
}

// Rendu .NET d'un flottant (culture invariante) : `421`, `20.7`, `0.11`.
// Python ecrit `421.0` pour le meme flottant (repr) : ecart de MISE EN PAGE, declare en tolerance.
static string FormeReel(double valeur) => valeur.ToString(CultureInfo.InvariantCulture);

// Rendu a `decimales` decimales, arrondi IEEE (comme `f"{x:.2f}"` de Python) : `0.06`, `0.69`.
static string FormeDecimales(double valeur, int decimales) => valeur.ToString("F" + decimales, CultureInfo.InvariantCulture);

// ============================================================ Cellule 8
// Donnees first-hand extraites des outputs des notebooks Audio :
//   A.1 Audio-05-1-AudioDiffusion-Latent-From-Scratch-Python.ipynb  (PR #16133, MERGED 2026-09-18)
//   A.2 Audio-05-2-Vocoder-From-Scratch-Python.ipynb                 (PR #16166, MERGED 2026-09-20)
//   B.4 Audio-06-1-Diffusion-Audio-SOTA-Python.ipynb             (PR #16198, MERGED)
//   B.5 Audio-06-2-Vocodeur-SOTA-Python.ipynb             (PR #16203, MERGED)
//
// Relecture 2026-11-12 : chaque valeur ci-dessous est confrontee a la sortie
// committée du carnet source (les 4 carnets relus cellule par cellule).
var data = new Dictionary<string, MesuresBloc>
{
    ["A1"] = new MesuresA1
    {
        notebook = "Audio-05-1-AudioDiffusion-Latent-From-Scratch-Python",
        cells = 48, code = 24, markdown = 24, exec = 24, errors = 0,
        LOC_impl = 472,
        encodeur_params = 7216, decodeur_params = 7240, UNet_params = 47296,
        training_time_s = 40,
        inter_intra_ratio = 13.72,
        latents_generes_sigma_ratio = 0.695,
    },
    ["A2"] = new MesuresA2
    {
        notebook = "Audio-05-2-Vocoder-From-Scratch-Python",
        cells = 54, code = 21, markdown = 33, exec = 21, errors = 0,
        LOC_impl = 173,
        generator_params_M = 30.76,
        MCD_initial_dB = 71.58, MCD_griffin_lim_dB = 32.31,
        upsampling_factor = 256,
    },
    ["B4"] = new MesuresB4
    {
        notebook = "Audio-06-1-Diffusion-Audio-SOTA-Python",
        cells = 35, code = 15, markdown = 20, exec = 15, errors = 0,
        LOC_appel_industriel = 8,
        text_encoder_M = 125.3, unet_M = 185.0, vae_M = 55.4, vocoder_M = 55.3,
        total_M = 421.0,
        MCD_distributionnel_dB = 20.7, MCD_reel_intra_classe_dB = 14.8,
    },
    ["B5"] = new MesuresB5
    {
        notebook = "Audio-06-2-Vocodeur-SOTA-Python",
        cells = 42, code = 15, markdown = 27, exec = 15, errors = 0,
        LOC_appel_industriel = 3,
        generator_M = 13.94,
        MCD_dB = 8.93, F0_RMSE_Hz = 4.9, F0_griffin_lim_Hz = 4.0,
        latence_froide_s = 0.25, latence_chaude_ms = 25,
        VRAM_GiB = 0.11, vitesse_x_reel = 122.3,
    },
};

var A1 = (MesuresA1)data["A1"];
var A2 = (MesuresA2)data["A2"];
var B4 = (MesuresB4)data["B4"];
var B5 = (MesuresB5)data["B5"];

// Exige : chaque bloc est coherent avec lui-meme (cellules = code + markdown,
// cellules de code = cellules executees, aucune erreur).
foreach (MesuresBloc bloc in new MesuresBloc[] { A1, A2, B4, B5 })
{
    if (bloc.cells != bloc.code + bloc.markdown)
    {
        throw new Exception($"Comptage incoherent pour {bloc.notebook}.");
    }
    if (bloc.exec != bloc.code || bloc.errors != 0)
    {
        throw new Exception($"Execution incoherent pour {bloc.notebook}.");
    }
}

// Exige : le total de parametres du Bloc A.1 vaut bien 61 752 (7216 + 7240 + 47296),
// le total annonce dans la prose de la cellule 2.
long paramsA1 = A1.encodeur_params + A1.decodeur_params + A1.UNet_params;
if (paramsA1 != 61752)
{
    throw new Exception($"Total des parametres du Bloc A.1 inattendu : {paramsA1}.");
}

// Exige : la valeur approchee "~0.06 (A.1)" du tableau est l'arrondi a deux decimales
// du total du Bloc A.1 exprime en millions.
double paramsA1M = (double)paramsA1 / 1_000_000.0;
if (FormeDecimales(paramsA1M, 2) != "0.06")
{
    throw new Exception($"Total du Bloc A.1 en millions inattendu : {paramsA1M}.");
}

// Exige : la valeur "A.1: latent sigma 0.69" du tableau est l'arrondi a deux decimales
// du rapport sigma mesure (0.695).
if (FormeDecimales(A1.latents_generes_sigma_ratio, 2) != "0.69")
{
    throw new Exception($"Rapport sigma du Bloc A.1 inattendu : {A1.latents_generes_sigma_ratio}.");
}

// Exige : le total "~59x d abstraction" des notes de bas de tableau est bien
// LOC_impl(Bloc A.1) / LOC_appel_industriel(Bloc B.4).
if (A1.LOC_impl / B4.LOC_appel_industriel != 59)
{
    throw new Exception("Le facteur d'abstraction affiche ne vaut pas 59.");
}

// Exige : le total "~421 M" du Bloc B.4 est la somme des quatre sous-composants.
double sommeB4 = B4.text_encoder_M + B4.unet_M + B4.vae_M + B4.vocoder_M;
if (Math.Abs(B4.total_M - sommeB4) > 1e-9)
{
    throw new Exception($"Total du Bloc B.4 incoherent : {B4.total_M} contre {sommeB4}.");
}

// Exige : chaque ligne du tableau fait exactement 84 caracteres (38 + 1 + 22 + 1 + 22),
// et chaque cellule de valeur tient dans 22 caracteres.
static string Ligne(string libelle, string a, string b)
{
    string ligne = $"{FormeTexte(libelle, 38)} {FormeCellule(a)} {FormeCellule(b)}";
    if (ligne.Length != 84)
    {
        throw new Exception($"Ligne de tableau mal formee ({ligne.Length} caracteres) : {libelle}");
    }
    return ligne;
}

string separateur = new string('=', 78);

Console.WriteLine(separateur);
Console.WriteLine($"{FormeTexte("Critere", 38)} {FormeTexte("Bloc A (scratch)", 22)} {FormeTexte("Bloc B (SOTA)", 22)}");
Console.WriteLine(separateur);

Console.WriteLine();
Console.WriteLine("-- Chaine AudioLDM (texte -> audio) --");
Console.WriteLine(Ligne("lignes de code coeur", $"{A1.LOC_impl} (A.1)", $"{B4.LOC_appel_industriel} (B.4)"));
Console.WriteLine(Ligne("parametres (M)", "~0.06 (A.1)", $"{FormeReel(B4.total_M)} (B.4)"));
Console.WriteLine(Ligne("MCD qualite (dB)", "A.1: latent sigma 0.69", $"{FormeReel(B4.MCD_distributionnel_dB)} (distrib.)"));
Console.WriteLine(Ligne("dependance", "torch + torchaudio", "diffusers + transformers"));

Console.WriteLine();
Console.WriteLine("-- Chaine vocodeur (mel -> waveform) --");
Console.WriteLine(Ligne("lignes de code coeur", $"{A2.LOC_impl} (A.2)", $"{B5.LOC_appel_industriel} (B.5)"));
Console.WriteLine(Ligne("parametres (M)", $"{FormeReel(A2.generator_params_M)} (A.2)", $"{FormeReel(B5.generator_M)} (B.5)"));
Console.WriteLine(Ligne("MCD qualite (dB)", $"{FormeReel(A2.MCD_initial_dB)} -> entrain.", $"{FormeReel(B5.MCD_dB)} (B.5)"));
Console.WriteLine(Ligne("latence inference", "selon subset (entrain.)", $"{B5.latence_chaude_ms} ms chaud (B.5)"));
Console.WriteLine(Ligne("VRAM (GiB)", "CPU ou GPU modeste", $"{FormeReel(B5.VRAM_GiB)} (B.5)"));
Console.WriteLine(Ligne("dependance", "torch + torchaudio", "transformers + torch"));

Console.WriteLine();
Console.WriteLine(separateur);
Console.WriteLine("Notes :");
Console.WriteLine(" - Bloc A mesure la *comprehension* (chaque couche est lisible et modifiable).");
Console.WriteLine(" - Bloc B mesure la *production* (qualite native, latence, determinisme industriel).");
Console.WriteLine(" - Le facteur ~59x d abstraction de B.4 vs A.1 documente la barriere du SOTA.");
Console.WriteLine(separateur);

// ------------------------------------------------------------------ types
// Les quatre entrees du dictionnaire source : un `record` par bloc.
// Les noms des proprietes sont les cles du dictionnaire source, conservees telles quelles.
record MesuresBloc
{
    public string notebook { get; init; } = "";
    public int cells { get; init; }
    public int code { get; init; }
    public int markdown { get; init; }
    public int exec { get; init; }
    public int errors { get; init; }
}

record MesuresA1 : MesuresBloc
{
    public int LOC_impl { get; init; }
    public long encodeur_params { get; init; }
    public long decodeur_params { get; init; }
    public long UNet_params { get; init; }
    public int training_time_s { get; init; }
    public double inter_intra_ratio { get; init; }
    public double latents_generes_sigma_ratio { get; init; }
}

record MesuresA2 : MesuresBloc
{
    public int LOC_impl { get; init; }
    public double generator_params_M { get; init; }
    public double MCD_initial_dB { get; init; }
    public double MCD_griffin_lim_dB { get; init; }
    public int upsampling_factor { get; init; }
}

record MesuresB4 : MesuresBloc
{
    public int LOC_appel_industriel { get; init; }
    public double text_encoder_M { get; init; }
    public double unet_M { get; init; }
    public double vae_M { get; init; }
    public double vocoder_M { get; init; }
    public double total_M { get; init; }
    public double MCD_distributionnel_dB { get; init; }
    public double MCD_reel_intra_classe_dB { get; init; }
}

record MesuresB5 : MesuresBloc
{
    public int LOC_appel_industriel { get; init; }
    public double generator_M { get; init; }
    public double MCD_dB { get; init; }
    public double F0_RMSE_Hz { get; init; }
    public double F0_griffin_lim_Hz { get; init; }
    public double latence_froide_s { get; init; }
    public int latence_chaude_ms { get; init; }
    public double VRAM_GiB { get; init; }
    public double vitesse_x_reel { get; init; }
}
