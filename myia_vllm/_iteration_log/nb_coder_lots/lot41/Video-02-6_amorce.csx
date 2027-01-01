// Amorce du spécifieur — Video-02-6-Video-Architecture-Licensing (jumeau C#, BCL .NET seule).
// Exécution : dotnet-script Video-02-6_amorce.csx
// Aucun #r, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier,
// aucun tirage aléatoire, aucune figure, aucune mesure du temps.
//
// Les blocs ci-dessous sont les cellules du jumeau C#, dans l'ordre du carnet source.

using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

#nullable enable

// La capture de sortie doit être en UTF-8 (la source imprime un tiret cadratin).
Console.OutputEncoding = Encoding.UTF8;

// Culture invariante : les formes rendues ne dependent pas de la locale du poste.
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// ===== Cellule 4 (code) — Section 2 : le verificateur de juridiction =====

Moteur.verdicts();

static class Moteur
{
    /// Un territoire exclu : son nom, tel qu'un verdict le cite, et ses codes pays
    /// (ISO-3166 alpha-2). Un code n'apparait que dans un seul territoire.
    public record Territoire(string Nom, string[] Codes);

    /// Un modele de la matrice de decision : ses axes de conformite et d'usage (poids ouverts,
    /// restriction territoriale UE, audio natif), la resolution maximale, la ligne de la serie
    /// qui le decrit et sa licence.
    public record Modele(string Nom, bool OpenWeights, bool GeoRestrictedUe, bool AudioNatif,
                         string ResolutionMax, string NotebookSeries, string Licence);

    /// Les territoires exclus au sens de l'article I.5, dans l'ordre ou la licence les enumere.
    public static readonly Territoire[] EXCLUDED_TERRITORIES = new[]
    {
        new Territoire("European Union", new[]
        {
            "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR",
            "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK",
            "SI", "ES", "SE",
        }),
        new Territoire("United Kingdom", new[] { "GB" }),
        new Territoire("Republic of Korea", new[] { "KR" }),
        new Territoire("United States of America", new[] { "US" }),
    };

    /// Les contextes reels (code pays ISO-3166 alpha-2, libelle lisible).
    public static readonly (string Code, string Label)[] CONTEXTES = new[]
    {
        ("FR", "France (user + ecoles EPITA/ECE/ESGF/EPF)"),
        ("DE", "Allemagne"),
        ("GB", "Royaume-Uni"),
        ("US", "Etats-Unis"),
        ("KR", "Coree du Sud"),
        ("CN", "Chine"),
        ("JP", "Japon"),
        ("BR", "Bresil"),
    };

    /// Le territoire exclu qui contient ce code pays, s'il y en a un.
    public static Territoire? territoire_exclu(string country_code)
    {
        string cc = country_code.ToUpperInvariant();
        foreach (var territoire in EXCLUDED_TERRITORIES)
        {
            foreach (var code in territoire.Codes)
            {
                if (code == cc)
                {
                    return territoire;
                }
            }
        }
        return null;
    }

    /// Vrai si le code pays (ISO-3166 alpha-2) est dans l'Applicable Territory : le monde entier
    /// hors des territoires exclus (Art. I.3).
    public static bool is_applicable_territory(string country_code)
    {
        return territoire_exclu(country_code) is null;
    }

    /// Un verdict lisible pour un deploiement envisage dans ce code pays.
    public static string deployment_verdict(string country_code, string label = "")
    {
        string ou = string.IsNullOrEmpty(label) ? country_code : label;
        if (is_applicable_territory(country_code))
        {
            return $"{ou} ({country_code}) : Applicable Territory — usage autorise sous la Community License";
        }
        // identifier quel territoire exclu
        var territoire = territoire_exclu(country_code);
        if (territoire is not null)
        {
            return $"{ou} ({country_code}) : EXCLUDED ({territoire.Nom}) — usage NON autorise, licence commerciale requise";
        }
        return $"{ou} ({country_code}) : indetermine";
    }

    /// Exige : chaque code pays n'appartient qu'a un seul territoire exclu.
    /// Route 1 : le total des codes comptes territoire par territoire ; route 2 : le nombre de
    /// codes distincts lus a plat. Les deux totaux doivent coincider.
    public static void verifier_territoires()
    {
        int totalParTerritoire = 0;
        var codesDistincts = new HashSet<string>();
        foreach (var territoire in EXCLUDED_TERRITORIES)
        {
            foreach (var code in territoire.Codes)
            {
                totalParTerritoire++;
                codesDistincts.Add(code);
            }
        }
        if (totalParTerritoire != codesDistincts.Count)
        {
            throw new InvalidOperationException("Un code pays apparait dans deux territoires exclus.");
        }
    }

    /// Exige : pour chaque contexte, is_applicable_territory est faux exactement quand le code
    /// est present dans la liste a plat des codes exclus (seconde route de lecture).
    public static void verifier_verdicts()
    {
        var codesExclus = new HashSet<string>();
        foreach (var territoire in EXCLUDED_TERRITORIES)
        {
            foreach (var code in territoire.Codes)
            {
                codesExclus.Add(code);
            }
        }
        foreach (var contexte in CONTEXTES)
        {
            bool parTerritoire = is_applicable_territory(contexte.Code);
            bool parListePlate = !codesExclus.Contains(contexte.Code.ToUpperInvariant());
            if (parTerritoire != parListePlate)
            {
                throw new InvalidOperationException("Les deux routes de lecture des territoires exclus divergent.");
            }
        }
    }

    /// Les verdicts pour nos contextes reels.
    public static void verdicts()
    {
        verifier_territoires();
        verifier_verdicts();
        foreach (var contexte in CONTEXTES)
        {
            Console.WriteLine(deployment_verdict(contexte.Code, contexte.Label));
        }
    }
}

// ===== Cellule 7 (code) — Section 4 : la matrice de decision =====

Matrice.matrice();

static class Matrice
{
    /// La matrice de decision : les modeles video de la serie et Sora, dans l'ordre du tableau
    /// `MODELES`. `GeoRestrictedUe` est vrai si la licence exclut des territoires (l'UE en
    /// particulier).
    public static readonly Moteur.Modele[] MODELES = new[]
    {
        new Moteur.Modele("MiniMax H3", true, true, true,
            "2K", "02-6 (ce notebook, descriptif)", "MiniMax H3 Community License (UE exclue)"),
        new Moteur.Modele("Wan 2.1/2.2", true, false, false,
            "1080p", "02-3 (executable localement)", "Apache 2.0 (permissive)"),
        new Moteur.Modele("HunyuanVideo", true, true, false,
            "1080p", "02-1 (executable localement)", "Tencent Hunyuan Community License (UE, UK, Coree du Sud exclus)"),
        new Moteur.Modele("LTX-2", true, false, true,
            "1080p", "02-5 (executable, audiovisuel conjoint)", "LTX-2 Community License (permissive UE)"),
        new Moteur.Modele("OpenAI Sora", false, false, true,
            "1080p", "04-3 (API cloud, sous quota/cout)", "API fermee (ToS OpenAI)"),
    };

    /// Les modeles utilisables en UE : ceux qui ne sont pas geo-restreints pour l'UE.
    public static List<Moteur.Modele> utilisables_en_ue(Moteur.Modele[] modeles)
    {
        var retenus = new List<Moteur.Modele>();
        foreach (var modele in modeles)
        {
            if (!modele.GeoRestrictedUe)
            {
                retenus.Add(modele);
            }
        }
        return retenus;
    }

    /// Les noms des modeles offrant l'audio natif synchronise.
    public static List<string> avec_audio_natif(Moteur.Modele[] modeles)
    {
        var noms = new List<string>();
        foreach (var modele in modeles)
        {
            if (modele.AudioNatif)
            {
                noms.Add(modele.Nom);
            }
        }
        return noms;
    }

    /// Exige : chaque axe booleen de la matrice prend ses deux valeurs (un axe constant ne
    /// laisserait rien a trancher).
    /// Exige : le nombre de modeles utilisables en UE, compte par le filtre et par le
    /// complement (total moins les geo-restreints), concorde.
    /// Exige : le nombre d'alternatives UE avec audio natif, compte par le filtre croise et
    /// par l'inclusion-exclusion, concorde.
    public static void verifier_matrice()
    {
        int total = MODELES.Length;
        int geoRestreints = 0;
        int audioNatif = 0;
        int geoRestreintsOuAudio = 0;
        int utilisables = 0;
        int sansAudio = 0;
        foreach (var modele in MODELES)
        {
            if (modele.GeoRestrictedUe)
            {
                geoRestreints++;
            }
            if (modele.AudioNatif)
            {
                audioNatif++;
            }
            if (modele.GeoRestrictedUe || modele.AudioNatif)
            {
                geoRestreintsOuAudio++;
            }
            if (!modele.GeoRestrictedUe)
            {
                utilisables++;
            }
            if (!modele.AudioNatif)
            {
                sansAudio++;
            }
        }
        if (geoRestreints == 0 || geoRestreints == total
            || audioNatif == 0 || audioNatif == total
            || utilisables == 0 || utilisables == total)
        {
            throw new InvalidOperationException("Un axe booleen de la matrice ne prend pas ses deux valeurs.");
        }
        if (utilisables != total - geoRestreints || audioNatif != total - sansAudio)
        {
            throw new InvalidOperationException("Les deux routes de comptage de la matrice divergent.");
        }
        int alternatives = 0;
        foreach (var modele in MODELES)
        {
            if (!modele.GeoRestrictedUe && modele.AudioNatif)
            {
                alternatives++;
            }
        }
        if (alternatives != utilisables + audioNatif - geoRestreintsOuAudio)
        {
            throw new InvalidOperationException("L'inclusion-exclusion ne redonne pas le nombre d'alternatives.");
        }
        // chaque modele affiche parmi les utilisables en UE est bien non geo-restreint
        foreach (var modele in utilisables_en_ue(MODELES))
        {
            if (modele.GeoRestrictedUe)
            {
                throw new InvalidOperationException("Un modele geo-restreint UE passe le filtre.");
            }
        }
    }

    /// La matrice : les modeles utilisables en UE, ceux qui offrent l'audio natif, puis les
    /// alternatives UE a H3 pour le cas 'video + audio natif'.
    public static void matrice()
    {
        verifier_matrice();
        Console.WriteLine("=== Modeles utilisables en UE (pas de restriction territoriale UE) ===");
        foreach (var modele in utilisables_en_ue(MODELES))
        {
            Console.WriteLine($"  - {modele.Nom,-16} | {modele.Licence}");
        }
        Console.WriteLine();
        Console.WriteLine("=== Modeles avec audio natif synchronise ===");
        Console.WriteLine("  " + string.Join(", ", avec_audio_natif(MODELES)));
        Console.WriteLine();
        Console.WriteLine("=== Alternatives UE a H3 pour le cas 'video + audio natif' ===");
        // H3 est exclus: on cherche les modeles utilisables en UE AVEC audio natif.
        var alternatives = new List<Moteur.Modele>();
        foreach (var modele in utilisables_en_ue(MODELES))
        {
            if (modele.AudioNatif)
            {
                alternatives.Add(modele);
            }
        }
        foreach (var modele in alternatives)
        {
            Console.WriteLine($"  - {modele.Nom,-16} | res {modele.ResolutionMax} | notebook {modele.NotebookSeries}");
        }
    }
}

// ===== Cellule 13 (code) — Exercice 1 : stub =====

#nullable enable

static class Exercice1
{
    /// Vrai si un appel API MiniMax H3 est autorise pour cet appelant et ce provider.
    ///
    /// Rappel (article V.4) : les sorties ne peuvent etre ni utilisees ni affichees hors
    /// Applicable Territory. L'appel est donc bloque des que l'appelant OU le provider est en
    /// territoire exclu. Rend `null` tant que rien n'est ecrit.
    public static bool? can_call_api(string country_code, string provider_region)
    {
        // Indice : reutilisez Moteur.is_applicable_territory(country_code), definie plus haut.
        // Etape 1 : verifier country_code (ou l'appelant consomme la sortie).
        // Etape 2 : verifier provider_region (ou la sortie est produite et affichee).
        // Etape 3 : rendre true seulement si les DEUX sont dans l'Applicable Territory.
        return null;   // TODO etudiant
    }
}

// Test rapide (a decommenter) :
// Console.WriteLine(Exercice1.can_call_api("FR", "CN"));   // attendu : False (FR = UE exclue)
// Console.WriteLine(Exercice1.can_call_api("JP", "CN"));   // attendu : True (les deux applicables)
// Console.WriteLine(Exercice1.can_call_api("JP", "US"));   // attendu : False (US exclue)
// L'appel ne produit aucune sortie tant que le stub rend `null`.

// ===== Cellule 15 (code) — Exercice 2 : stub =====

#nullable enable

static class Exercice2
{
    /// Les modeles de la matrice qui satisfont toutes les exigences, cumulativement :
    ///   - `pays` (ISO alpha-2) : le modele doit etre utilisable dans ce pays ;
    ///   - `audio_natif` : le modele doit (ou non) offrir l'audio natif ;
    ///   - `open_weights` : le modele doit (ou non) etre a poids ouverts.
    /// Une exigence `null` n'est pas prise en compte. Rend `null` tant que rien n'est ecrit.
    public static List<Moteur.Modele>? choisir_modele_conforme(string? pays, bool? audio_natif, bool? open_weights)
    {
        // Indice : filtrer Matrice.MODELES en cumulatif. Pour `pays`, ecarter les geo-restreints UE
        // si le pays est dans l'UE (Moteur.is_applicable_territory rend alors false).
        List<Moteur.Modele>? resultats = null;   // TODO etudiant
        return resultats;                        // TODO etudiant
    }
}

// Test rapide (a decommenter) :
// foreach (var m in Exercice2.choisir_modele_conforme("FR", true, true) ?? new List<Moteur.Modele>())
// {
//     Console.WriteLine($"  conforme : {m.Nom}");
// }
// attendu : LTX-2 (UE-ok, audio natif, open-weights). H3 exclu (UE), Sora exclu (pas
// open-weights).
// L'appel ne produit aucune sortie tant que le stub rend `null`.

// ===== Cellule 17 (code) — Exercice 3 : stub =====

#nullable enable

static class Exercice3
{
    /// Les entites geographiques connues, citees par le carnet pour la detection d'une clause
    /// d'exclusion dans un texte de licence arbitraire.
    public static readonly string[] ENTITES_CONNUES = new[]
    {
        "European Union", "United Kingdom", "United States", "United States of America",
        "Republic of Korea", "China", "Japan", "France", "Germany", "Brazil",
    };

    /// Les entites geographiques citees dans une clause d'exclusion d'un texte de licence.
    ///
    /// Recherche des amorces de clause ('excluding', 'Excluded Territories', 'not permitted in',
    /// 'not authorized in'), puis extrait les noms de pays ou regions connus qui suivent.
    /// Rend `null` tant que rien n'est ecrit.
    public static List<string>? detecte_restriction_territoriale(string texte_licence)
    {
        // Indice : pour chaque entite connue (ENTITES_CONNUES), verifier si elle apparait dans le
        // texte A PROXIMITE d'une amorce de clause d'exclusion (pas n'importe ou : une licence
        // peut citer un pays pour d'autres raisons). Une approche simple : chercher l'amorce,
        // puis scanner les N caracteres qui suivent.
        List<string>? trouvees = null;   // TODO etudiant
        return trouvees;                 // TODO etudiant
    }
}

// Test rapide (a decommenter), avec un extrait de la licence H3 :
// string extrait = "\"Excluded Territories\" means the European Union, the United Kingdom,\n"
//                + "the Republic of Korea and the United States of America.";
// Console.WriteLine(Exercice3.detecte_restriction_territoriale(extrait)?.Count);
// attendu : les 4 territoires excludes
// L'appel ne produit aucune sortie tant que le stub rend `null`.
