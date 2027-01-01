// Amorce de portage C# -- ANALYSE-14-Euler-Navier-Stokes
//
// Exécution : dotnet-script ANALYSE-14_amorce.csx
// Les quatre cellules de code du carnet sont concaténées dans l'ordre (cellules 9, 11, 13, 15).
//
// Deux écarts de forme, sans effet sur la sortie, sont assumés et documentés :
//  (1) les `using` des cellules sont regroupés en tête de fichier (C# exige les directives
//      `using` hors de tout bloc ; dans le carnet .net-csharp, chaque cellule porte les siens) ;
//  (2) chaque cellule est encadrée par des accolades, ce qui reproduit la portée d'une cellule
//      du noyau .net-csharp (le carnet déclare `resultat` dans les cellules 11, 13 et 15) ;
//      la classe `Formes`, déclarée dans la cellule 9 du carnet, est placée en fin de fichier
//      parce que C# exige les déclarations de types après les instructions de premier niveau.

using System;
using System.Collections.Generic;
using System.Globalization;

// ===== CELLULE 9 =====
{
    // Exemple guide : classifier un enonce temoin a partir des tableaux 1.1 et 1.2.

    CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
    CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

    // Les deux verdicts possibles : "etabli" (mesure du gate, tableau 1.1) ou "non-claim"
    // (ce qu'aucune mesure ne dit, tableau 1.2).
    var VERDICTS = new[] { "etabli", "non-claim" };
    Array.Sort(VERDICTS, StringComparer.Ordinal);

    // L'enonce temoin et son verdict (mesure du gate, pas un non-claim).
    (string enonce, string verdict) enonce_temoin() => (
        "L'artefact a ete accepte par deux noyaux independants.",
        "etabli"
    );

    // Lecture du tableau 1.1 : l'acceptation par les deux noyaux est une mesure du gate,
    // donc cet enonce est ETABLI (il ne figure pas parmi les non-claims du tableau 1.2).
    var (enonce, verdict) = enonce_temoin();

    // Exige : le verdict rendu est l'un des deux verdicts de l'enumeration -- deux routes du
    // jumeau comparees (l'enumeration declaree et le verdict rendu), jamais une sortie Python.
    if (Array.IndexOf(VERDICTS, verdict) < 0)
        throw new InvalidOperationException("verdict rendu hors de l'enumeration des deux verdicts");

    Console.WriteLine($"Enonce temoin : {enonce}");
    Console.WriteLine($"Verdict : [{verdict}] -- mesure du gate (tableau 1.1), pas un non-claim (tableau 1.2).");
}

// ===== CELLULE 11 =====
{
    // Exercice 1 - Trier six enonces : etabli par un gate vert, ou non-claim
    // Etape 1 : ecrire le dictionnaire reponses, une valeur par numero
    // Etape 2 : le relire en regard des tableaux des sections 1.1 et 1.2
#nullable enable

    // Les six enonces a classer (exercice 1).
    var enonces = new (int numero, string enonce)[]
    {
        (1, "L'artefact a ete accepte par deux noyaux independants."),
        (2, "L'exposition mathematique qui accompagne l'artefact est juste."),
        (3, "Les onze declarations porteuses n'utilisent pas sorryAx."),
        (4, "L'enonce formalise est nouveau et interessant."),
        (5, "Le candidat construit est bien l'objet que le defi visait."),
        (6, "Aucun processus orphelin ne subsiste apres la mesure."),
    };

    // Les deux valeurs de l'enumeration (tableau 1.1 : "etabli" ; tableau 1.2 : "non-claim").
    var LABELS = new[] { "etabli", "non-claim" };
    Array.Sort(LABELS, StringComparer.Ordinal);

    // TODO etudiant : remplacer null par la liste triee des six couples (numero, valeur).
    (int numero, string valeur)[]? resultat = null;

    if (resultat is null)
    {
        Console.WriteLine("Exercice a completer : tri des six enonces.");
        Console.WriteLine("Valeurs attendues pour chacun : " + Formes.ListeDeChaines(LABELS));
    }
    else
    {
        var hors_jeu = new List<int>();
        var repondus = new List<int>();
        foreach (var (numero, valeur) in resultat)
        {
            if (Array.IndexOf(LABELS, valeur) < 0) hors_jeu.Add(numero);
            repondus.Add(numero);
        }

        var manquants = new List<int>();
        foreach (var enonce in enonces)
            if (!repondus.Contains(enonce.numero)) manquants.Add(enonce.numero);
        manquants.Sort();

        foreach (var (numero, valeur) in resultat)
        {
            string enonce = "";
            foreach (var item in enonces)
                if (item.numero == numero) { enonce = item.enonce; break; }
            Console.WriteLine($"{numero}. [{valeur}] {enonce}");
        }
        Console.WriteLine("Valeurs hors enumeration : " + Formes.ListeDEntiersOu(hors_jeu, "aucune"));
        Console.WriteLine("Enonces sans reponse : " + Formes.ListeDEntiersOu(manquants, "aucun"));
    }
}

// ===== CELLULE 13 =====
{
    // Exercice 2 - Nommer l'ecart qui manque dans trois raisonnements
    // Etape 1 : ecrire le dictionnaire ecarts, une valeur par lettre
    // Etape 2 : le relire en regard des trois ecarts de la section 1.3
#nullable enable

    // Les trois raisonnements de l'exercice 2.
    var raisonnements = new (string lettre, string raisonnement)[]
    {
        ("A", "Le theoreme d'exclusion accepte vaut pour toutes les solutions admissibles."),
        ("B", "L'enonce formalise est bien l'enonce du probleme du millenaire."),
        ("C", "Un noyau qui accepte dispense du jugement de la communaute."),
    };

    // Les trois ecarts possibles (portee, enonce, arbitrage).
    var ECARTS = new[] { "portee", "enonce", "arbitrage" };
    Array.Sort(ECARTS, StringComparer.Ordinal);

    // TODO etudiant : remplacer null par la liste triee des trois couples (lettre, ecart).
    (string lettre, string ecart)[]? resultat = null;

    if (resultat is null)
    {
        Console.WriteLine("Exercice a completer : nommer l'ecart manquant de A, B et C.");
        Console.WriteLine("Valeurs attendues pour chacun : " + Formes.ListeDeChaines(ECARTS));
    }
    else
    {
        var hors_jeu = new List<string>();
        var repondus = new List<string>();
        foreach (var (lettre, ecart) in resultat)
        {
            if (Array.IndexOf(ECARTS, ecart) < 0) hors_jeu.Add(lettre);
            repondus.Add(lettre);
        }

        var manquants = new List<string>();
        foreach (var raisonnement in raisonnements)
            if (!repondus.Contains(raisonnement.lettre)) manquants.Add(raisonnement.lettre);
        manquants.Sort(StringComparer.Ordinal);

        foreach (var (lettre, ecart) in resultat)
        {
            string raisonnement = "";
            foreach (var item in raisonnements)
                if (item.lettre == lettre) { raisonnement = item.raisonnement; break; }
            Console.WriteLine($"{lettre}. [{ecart}] {raisonnement}");
        }
        Console.WriteLine("Valeurs hors enumeration : " + Formes.ListeDeChainesOu(hors_jeu, "aucune"));
        Console.WriteLine("Raisonnements sans reponse : " + Formes.ListeDeChainesOu(manquants, "aucun"));
    }
}

// ===== CELLULE 15 =====
{
    // Exercice 3 - Un resume qui dit plus que ses feuilles (exemple joue, invente)
    // Etape 1 : completer la fonction rederiver
    // Etape 2 : comparer son resultat au champ synthese
#nullable enable

    // Le rapport de l'exemple joue : sa synthese et ses feuilles, dans l'ordre du rapport.
    var rapport_jouet = (
        gate: "exemple-jouet",
        synthese: true,
        feuilles: new (string nom, bool valeur)[]
        {
            ("processus_termine", true),
            ("empreinte_concorde", true),
            ("confinement_verifie", false),
            ("aucun_orphelin", true),
        });

    // Conjonction des feuilles du rapport : true si toutes sont vraies, false sinon.
    //
    // TODO etudiant : remplacer le corps par la conjonction des feuilles.
    bool? rederiver((string gate, bool synthese, (string nom, bool valeur)[] feuilles) rapport) => null;

    var verdict = rederiver(rapport_jouet);

    if (verdict is null)
    {
        Console.WriteLine("Exercice a completer : re-derivation du verdict depuis les feuilles.");
        Console.WriteLine("Feuilles de l'exemple joue : " + Formes.DictionnaireFeuilles(rapport_jouet.feuilles));
    }
    else
    {
        Console.WriteLine("Synthese annoncee : " + Formes.Booleen(rapport_jouet.synthese));
        Console.WriteLine("Verdict re-derive : " + Formes.Booleen(verdict.Value));
        var fausses = new List<string>();
        foreach (var feuille in rapport_jouet.feuilles)
            if (!feuille.valeur) fausses.Add(feuille.nom);
        Console.WriteLine("Feuilles fausses : " + Formes.ListeDeChainesOu(fausses, "aucune"));
        if (verdict.Value != rapport_jouet.synthese)
            Console.WriteLine("Le resume et les feuilles ne disent pas la meme chose.");
    }
}

// ===== TYPES (declares dans la cellule 9 du carnet) =====

/// <summary>Formes rendues comme Python les imprime.</summary>
static class Formes
{
    /// <summary>Une liste Python de chaines : ['a', 'b'] (simples quotes, separateur ", ").</summary>
    public static string ListeDeChaines(string[] valeurs)
    {
        var morceaux = new string[valeurs.Length];
        for (int i = 0; i < valeurs.Length; i++) morceaux[i] = "'" + valeurs[i] + "'";
        return "[" + string.Join(", ", morceaux) + "]";
    }

    /// <summary>Une liste Python de chaines, ou le texte de repli si elle est vide.</summary>
    public static string ListeDeChainesOu(List<string> valeurs, string vide)
    {
        if (valeurs.Count == 0) return vide;
        return ListeDeChaines(valeurs.ToArray());
    }

    /// <summary>Une liste Python d'entiers : [1, 2].</summary>
    public static string ListeDEntiers(List<int> valeurs)
    {
        var morceaux = new string[valeurs.Count];
        for (int i = 0; i < valeurs.Count; i++) morceaux[i] = valeurs[i].ToString(CultureInfo.InvariantCulture);
        return "[" + string.Join(", ", morceaux) + "]";
    }

    /// <summary>Une liste Python d'entiers, ou le texte de repli si elle est vide.</summary>
    public static string ListeDEntiersOu(List<int> valeurs, string vide)
    {
        if (valeurs.Count == 0) return vide;
        return ListeDEntiers(valeurs);
    }

    /// <summary>Un booleen comme l'imprime Python : True / False.</summary>
    public static string Booleen(bool valeur)
    {
        if (valeur) return "True";
        return "False";
    }

    /// <summary>Un dictionnaire Python : {'cle': True, 'autre': False}.</summary>
    public static string DictionnaireFeuilles((string nom, bool valeur)[] feuilles)
    {
        var morceaux = new string[feuilles.Length];
        for (int i = 0; i < feuilles.Length; i++)
            morceaux[i] = "'" + feuilles[i].nom + "': " + Booleen(feuilles[i].valeur);
        return "{" + string.Join(", ", morceaux) + "}";
    }
}
