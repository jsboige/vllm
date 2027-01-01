// --- cellule 2 ---
// Convertir entre kelvin et électron-volts, puis contrôler le pont par deux valeurs publiées
// (tableau 1.1, p. 137).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;

// Culture invariante : les nombres s'écrivent au point décimal, comme dans la source.
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// Contrôle : silencieux quand la condition est vraie, exception portant le libellé sinon.
static void Exige(bool condition, string libelle)
{
    if (!condition) throw new InvalidOperationException("Contrôle échoué : " + libelle);
}
// Formatage invariant : même arrondi à l'affichage, point décimal quelle que soit la culture du fil.
static string F(double x, string format) => x.ToString(format, CultureInfo.InvariantCulture);
// Notation scientifique : exposant en minuscule, signé, sur deux chiffres ; « signe » force le « + » devant la mantisse.
static string Sci(double x, int decimales, bool signe = false)
{
    string brut = x.ToString("0." + new string('0', decimales) + "E+00", CultureInfo.InvariantCulture);
    int i = brut.IndexOf('E');
    int exposant = int.Parse(brut[(i + 1)..], CultureInfo.InvariantCulture);
    string mantisse = brut[..i];
    if (signe && x >= 0.0) mantisse = "+" + mantisse;
    return mantisse + "e" + (exposant < 0 ? "-" : "+") + Math.Abs(exposant).ToString("00", CultureInfo.InvariantCulture);
}

const double k = 1.380649e-23;                // J/K, définie
const double N_A = 6.02214076e23;             // 1/mol, définie
const double c = 299792458.0;                 // m/s, définie
const double h = 6.62607015e-34;              // J s, définie
const double electronvolt = 1.602176634e-19;  // J, définie
const double G_N = 6.67430e-11;               // m^3/(kg s^2), avec incertitude
const double m_e = 9.1093837015e-31;          // kg, avec incertitude
const double rydberg = 13.605693122994;       // eV, énergie de Rydberg
double hbar = h / (2 * Math.PI);

// Entier le plus proche, groupé par milliers avec une espace.
static string espaces(double valeur) => valeur.ToString("N0", CultureInfo.InvariantCulture).Replace(",", " ");

double k_eV = k / electronvolt;             // eV/K
double kelvin_par_eV = electronvolt / k;    // K par eV
double kT_300 = k_eV * 300.0;               // eV
const double inverse_publie = 38.681740;    // 1/eV, lu dans la table
const double incertitude_inverse = 0.000022;  // 1/eV
double ecart_k = k_eV / 8.617333262e-5 - 1.0;
double ecart_inverse = (1.0 / kT_300) / inverse_publie - 1.0;
Exige(Math.Abs(ecart_k) < 1e-9, "|ecart_k| < 1e-9");
Exige(Math.Abs(ecart_inverse) < incertitude_inverse / inverse_publie, "|ecart_inverse| < incertitude relative publiée");
// Seconde voie : les deux sens de la conversion sont inverses l'un de l'autre.
Exige(Math.Abs(kelvin_par_eV * k_eV - 1.0) < 1e-15, "kelvin_par_eV * k_eV = 1");

Console.WriteLine($"Constante de Boltzmann : {Sci(k_eV, 9)} eV/K ; la table donne 8.617 333 262... e-5 "
    + $"(écart relatif {Sci(ecart_k, 1, signe: true)}).");
Console.WriteLine($"1 eV correspond à {F(kelvin_par_eV, "F1")} K ; 1 K correspond à {F(1e3 / kelvin_par_eV, "F6")} meV.");
Console.WriteLine($"Produit N_A k : {F(N_A * k, "F9")} J/(mol K).");
Console.WriteLine($"À 300 K, kT = {F(kT_300, "F6")} eV ; son inverse vaut {F(1.0 / kT_300, "F6")} eV^-1 ; "
    + "la table donne [38.681 740(22)]^-1 eV.");
Console.WriteLine($"Écart relatif sur cet inverse : {Sci(ecart_inverse, 1, signe: true)} ; "
    + $"incertitude relative annoncée : {Sci(incertitude_inverse / inverse_publie, 1)}.");

// --- cellule 5 ---
double? temperature_de_planck(double G_N, double hbar, double c, double k)
{
    // TODO étudiant : former une température à partir des quatre constantes.
    // Indice : partir de la masse de Planck et convertir son énergie de repos en kelvin.
    return null;
}

Console.WriteLine("Exercice 1 à compléter.");

// --- cellule 7 ---
// Convertir trois températures de natures différentes, avec le même facteur de conversion.
const double T0 = 2.7255;                // K, mesurée : température actuelle du fond diffus (tableau 2.1, p. 138)
const double incertitude_T0 = 0.0006;    // K
const double L_soleil = 3.828e26;        // W, nominale
const double R_soleil = 6.957e8;         // m, nominal
const double T_nominale = 5772.0;        // K, nominale

double sigma = Math.Pow(Math.PI, 2) * Math.Pow(k, 4) / (60 * Math.Pow(hbar, 3) * Math.Pow(c, 2));
double T_eff = Math.Pow(L_soleil / (4 * Math.PI * Math.Pow(R_soleil, 2) * sigma), 0.25);
Exige(Math.Abs(T_eff / T_nominale - 1.0) < 1e-3, "T_eff / T_nominale - 1.0");
// Seconde voie de sigma : la même constante sous sa forme en h, 2 pi^5 k^4 / (15 h^3 c^2).
double sigma_par_h = 2.0 * Math.Pow(Math.PI, 5) * Math.Pow(k, 4) / (15.0 * Math.Pow(h, 3) * Math.Pow(c, 2));
Exige(Math.Abs(sigma_par_h / sigma - 1.0) < 1e-12, "sigma par la forme en h");

Console.WriteLine($"Mesurée : T0 = {F(T0, "R")} ± {F(incertitude_T0, "R")} K, soit k T0 = {F(1e3 * k_eV * T0, "F4")} ± "
    + $"{F(1e3 * k_eV * incertitude_T0, "F4")} meV.");
Console.WriteLine($"Sortie de modèle : T_eff = {F(T_eff, "F1")} K pour L et R nominaux ; "
    + $"la table annonce {F(T_nominale, "F0")} K.");
Console.WriteLine($"Échelle : l'énergie de Rydberg, {F(rydberg, "F4")} eV, correspond à "
    + $"{espaces(rydberg * kelvin_par_eV)} K.");
Console.WriteLine($"Constante de Stefan-Boltzmann recalculée : {Sci(sigma, 9)} W m^-2 K^-4.");

// --- cellule 10 ---
// Tracer le facteur de Boltzmann à trois températures, autour d'une même énergie caractéristique.
double T_echelle = rydberg / k_eV;             // K, échelle de l'énergie de Rydberg

// Grille régulière : pas (fin - debut) / (nombre - 1), points debut + i * pas, dernier point = fin.
static double[] linspace(double debut, double fin, int nombre)
{
    double pas = (fin - debut) / (nombre - 1);
    double[] valeurs = new double[nombre];
    for (int i = 0; i < nombre - 1; i++) valeurs[i] = debut + i * pas;
    valeurs[nombre - 1] = fin;
    return valeurs;
}
double[] energies = linspace(0.0, 4.0, 401);   // en unités de l'énergie de Rydberg

// Les trois caractères marquants du format sont échappés dans les textes.
static string echappe(string texte) => texte.Replace("&", "&amp;").Replace("<", "&lt;").Replace(">", "&gt;");

// Figure 1 (900 x 450), tracée à la main : facteur de Boltzmann contre l'énergie,
// axe vertical logarithmique. Une courbe qui passe sous la limite basse de l'axe s'arrête au franchissement.
static string figure_boltzmann(double[] abscisses, double echelle, (double T, string couleur)[] series)
{
    const double gauche = 75.0, droite = 880.0, haut = 15.0, bas = 395.0;   // cadre du panneau, en pixels
    const double y_bas = 1e-16, y_haut = 1.5;        // limites de l'axe vertical
    double log_bas = Math.Log10(y_bas), log_haut = Math.Log10(y_haut);
    double x_max = abscisses[^1];
    double X(double e) => gauche + (droite - gauche) * e / x_max;
    double Y(double y) => bas - (bas - haut) * (Math.Log10(y) - log_bas) / (log_haut - log_bas);
    var svg = new StringBuilder();
    svg.Append("<svg xmlns='http://www.w3.org/2000/svg' width='900' height='450' font-family='sans-serif' font-size='12'>\n");
    svg.Append("<rect x='0' y='0' width='900' height='450' fill='#ffffff'/>\n");
    // Graduations de l'axe des énergies : tous les 0,5, de 0 à x_max.
    for (int i = 0; i <= 8; i++)
    {
        double e = 0.5 * i, x = X(e);
        svg.Append($"<line x1='{F(x, "0.##")}' y1='{F(bas, "0.##")}' x2='{F(x, "0.##")}' y2='{F(bas + 6.0, "0.##")}' stroke='#000000'/>\n");
        svg.Append($"<text x='{F(x, "0.##")}' y='{F(bas + 22.0, "0.##")}' text-anchor='middle'>{F(e, "F1")}</text>\n");
    }
    // Graduations de l'axe vertical : une étiquette tous les deux exposants, de 1e-16 à 1.
    for (int exposant = -16; exposant <= 0; exposant += 2)
    {
        double y = Y(Math.Pow(10.0, exposant));
        svg.Append($"<line x1='{F(gauche - 6.0, "0.##")}' y1='{F(y, "0.##")}' x2='{F(gauche, "0.##")}' y2='{F(y, "0.##")}' stroke='#000000'/>\n");
        svg.Append($"<text x='{F(gauche - 8.0, "0.##")}' y='{F(y + 4.0, "0.##")}' text-anchor='end'>{(exposant == 0 ? "1" : "1e" + exposant)}</text>\n");
    }
    // Graduations mineures : les multiples de 2 à 9 de chaque puissance de dix.
    for (int exposant = -16; exposant <= 0; exposant++)
        for (int multiple = 2; multiple <= 9; multiple++)
        {
            double y = multiple * Math.Pow(10.0, exposant);
            if (y > y_haut) break;
            svg.Append($"<line x1='{F(gauche - 3.5, "0.##")}' y1='{F(Y(y), "0.##")}' x2='{F(gauche, "0.##")}' y2='{F(Y(y), "0.##")}' stroke='#000000'/>\n");
        }
    svg.Append($"<rect x='{F(gauche, "0.##")}' y='{F(haut, "0.##")}' width='{F(droite - gauche, "0.##")}' height='{F(bas - haut, "0.##")}' fill='none' stroke='#000000'/>\n");
    // Courbes : une par température, avec son étiquette de légende.
    foreach (var (T, couleur) in series)
    {
        var points = new List<string>();
        for (int i = 0; i < abscisses.Length; i++)
        {
            double y = Math.Exp(-abscisses[i] * echelle / T);
            if (y < y_bas)
            {
                // Sous la limite basse de l'axe : dernier point au franchissement, en échelle logarithmique.
                double y0 = Math.Exp(-abscisses[i - 1] * echelle / T);
                double part = (Math.Log10(y0) - log_bas) / (Math.Log10(y0) - Math.Log10(y));
                double e = abscisses[i - 1] + part * (abscisses[i] - abscisses[i - 1]);
                points.Add($"{F(X(e), "0.##")},{F(bas, "0.##")}");
                break;
            }
            points.Add($"{F(X(abscisses[i]), "0.##")},{F(Y(y), "0.##")}");
        }
        svg.Append($"<polyline points='{string.Join(" ", points)}' fill='none' stroke='{couleur}' stroke-width='1.5'/>\n");
    }
    // Ligne pointillée : E égale l'énergie de Rydberg.
    svg.Append($"<line x1='{F(X(1.0), "0.##")}' y1='{F(haut, "0.##")}' x2='{F(X(1.0), "0.##")}' y2='{F(bas, "0.##")}' stroke='#666666' stroke-width='1.5' stroke-dasharray='1.5,3'/>\n");
    // Légende, en bas à droite : un échantillon de trait, puis l'étiquette de chaque série.
    svg.Append($"<rect x='{F(droite - 212.0, "0.##")}' y='{F(bas - 92.0, "0.##")}' width='205' height='85' fill='#ffffff' fill-opacity='0.8' stroke='#cccccc'/>\n");
    int ligne = 0;
    foreach (var (T, couleur) in series)
    {
        double y = bas - 92.0 + 18.0 + 23.0 * ligne;
        svg.Append($"<line x1='{F(droite - 202.0, "0.##")}' y1='{F(y, "0.##")}' x2='{F(droite - 172.0, "0.##")}' y2='{F(y, "0.##")}' stroke='{couleur}' stroke-width='1.5'/>\n");
        svg.Append($"<text x='{F(droite - 164.0, "0.##")}' y='{F(y + 4.0, "0.##")}'>T = {echappe(espaces(T))} K</text>\n");
        ligne++;
    }
    // Noms des axes ; celui de l'axe vertical est lu de bas en haut.
    svg.Append($"<text x='{F((gauche + droite) / 2.0, "0.##")}' y='{F(bas + 45.0, "0.##")}' text-anchor='middle'>Énergie E au-dessus du fondamental, en unités de Rydberg</text>\n");
    svg.Append("<text x='22' y='205' text-anchor='middle' transform='rotate(-90 22 205)'>Facteur de Boltzmann exp(-E/kT)</text>\n");
    svg.Append("</svg>\n");
    return svg.ToString();
}

string svg_boltzmann = figure_boltzmann(energies, T_echelle, new[] { (T_echelle, "#1f77b4"), (20000.0, "#ff7f0e"), (T_nominale, "#2ca02c") });
Exige(svg_boltzmann.StartsWith("<svg ") && svg_boltzmann.EndsWith("</svg>\n"), "figure 1 construite");
// Dans le carnet, la figure s'affiche ici : display(new PlotSvg(svg_boltzmann));

foreach (double T in new[] { T_echelle, T_nominale, T0 })
{
    double rapport = T_echelle / T;
    // Seconde voie : E/kT par les énergies (eV/eV) et par les températures (K/K) donnent le même rapport.
    Exige(Math.Abs(rydberg / (k_eV * T) / rapport - 1.0) < 1e-12, "E/kT par les énergies et par les températures");
    Console.WriteLine($"T = {F(T, "N2").Replace(",", " ")} K ; kT = {F(k_eV * T, "G6")} eV ; E/kT = {F(rapport, "G6")} ; "
        + $"facteur à E = Rydberg : 10^({F(-rapport / Math.Log(10), "F1")})");
}

// --- cellule 13 ---
// Recalculer les constantes et densités publiées, puis mesurer l'écart à la valeur publiée.
const double zeta3 = 1.202056903159594;  // fonction zêta de Riemann en 3

// Cherche le changement de signe de `fonction` sur `bornes`, où elle est décroissante.
static double racine_par_bissection(Func<double, double> fonction, (double bas, double haut) bornes, int iterations = 100)
{
    var (bas, haut) = bornes;
    for (int i = 0; i < iterations; i++)
    {
        double milieu = 0.5 * (bas + haut);
        if (fonction(milieu) > 0.0) bas = milieu;
        else haut = milieu;
    }
    return 0.5 * (bas + haut);
}

// Seconde route des racines : la méthode de Newton, la dérivée étant prise par différence centrée.
static double racine_par_newton(Func<double, double> fonction, double depart, int iterations = 60)
{
    const double d = 1e-6;
    double x = depart;
    for (int i = 0; i < iterations; i++)
        x = x - fonction(x) / ((fonction(x + d) - fonction(x - d)) / (2.0 * d));
    return x;
}

static double ecart_relatif(double calculee, double publiee)
{
    return calculee / publiee - 1.0;
}

double x_longueur = racine_par_bissection(x => 5.0 * (1.0 - Math.Exp(-x)) - x, (1.0, 10.0));
double x_frequence = racine_par_bissection(x => 3.0 * (1.0 - Math.Exp(-x)) - x, (1.0, 10.0));
double wien = h * c / (k * x_longueur);
Exige(Math.Abs(ecart_relatif(wien, 2.897771955e-3)) < 1e-9, "|écart relatif de b| < 1e-9");
Exige(Math.Abs(ecart_relatif(sigma, 5.670374419e-8)) < 1e-9, "|écart relatif de sigma| < 1e-9");
// Secondes voies : les deux racines retrouvées par Newton, et un contre-témoin de la bissection — hors de son
// hypothèse (fonction décroissante), elle rejoint la borne haute au lieu de la racine.
Exige(Math.Abs(racine_par_newton(x => 5.0 * (1.0 - Math.Exp(-x)) - x, 5.5) - x_longueur) < 1e-10, "x_longueur par Newton");
Exige(Math.Abs(racine_par_newton(x => 3.0 * (1.0 - Math.Exp(-x)) - x, 3.0) - x_frequence) < 1e-10, "x_frequence par Newton");
Exige(Math.Abs(racine_par_bissection(x => x - 3.0, (1.0, 10.0)) - 10.0) < 1e-9, "contre-témoin : fonction croissante");

double hbar_c = hbar * c / electronvolt * 100.0;  // eV cm
double kT0_sur_hbar_c = k_eV * T0 / hbar_c;       // 1/cm
double n_gamma0 = 2.0 * zeta3 / Math.Pow(Math.PI, 2) * Math.Pow(kT0_sur_hbar_c, 3);
double u_gamma0 = Math.Pow(Math.PI, 2) / 15.0 * k_eV * T0 * Math.Pow(kT0_sur_hbar_c, 3);  // eV/cm^3
double g_par_eV = electronvolt / Math.Pow(c, 2) * 1000.0;                         // masse, en g, d'un eV
double rho_gamma0 = u_gamma0 * g_par_eV;                                // g/cm^3
Exige(Math.Abs(ecart_relatif(n_gamma0, 410.7)) < 0.3 / 410.7, "|écart relatif de n_gamma| < incertitude publiée : (3)");
Exige(Math.Abs(ecart_relatif(rho_gamma0, 4.645e-34)) < 0.0004 / 4.645, "|écart relatif de rho_gamma| < incertitude publiée : (4)");

Console.WriteLine($"sigma recalculée : {Sci(sigma, 9)} W m^-2 K^-4 ; "
    + $"écart relatif {Sci(ecart_relatif(sigma, 5.670374419e-8), 1, signe: true)}.");
Console.WriteLine($"x au pic : par longueur d'onde {F(x_longueur, "F6")} ; par fréquence {F(x_frequence, "F6")}.");
Console.WriteLine($"b recalculée : {Sci(wien, 9)} m K ; écart relatif {Sci(ecart_relatif(wien, 2.897771955e-3), 1, signe: true)}.");
Console.WriteLine($"Pic du Soleil : {F(wien / T_nominale * 1e9, "F1")} nm ; pic du fond diffus : {F(wien / T0 * 1e3, "F4")} mm.");
Console.WriteLine($"kT0/(hbar c) : {F(kT0_sur_hbar_c, "F5")} cm^-1 ; la note donne 11.902 35 (T/2.7255)/cm.");
Console.WriteLine($"n_gamma : {F(n_gamma0, "F4")} cm^-3 ; publié 410.7(3) ; "
    + $"écart relatif {Sci(ecart_relatif(n_gamma0, 410.7), 1, signe: true)}.");
Console.WriteLine($"Énergie volumique : {F(u_gamma0, "F5")} eV cm^-3 ; la table donne environ 0.260.");
Console.WriteLine($"Masse volumique : {Sci(rho_gamma0, 5)} g cm^-3 ; publié 4.645(4)e-34 ; "
    + $"écart relatif {Sci(ecart_relatif(rho_gamma0, 4.645e-34), 1, signe: true)}.");

// --- cellule 16 ---
double? sigma_par_integrale(IReadOnlyList<double> x)
{
    // TODO étudiant : intégrer numériquement le spectre réduit et en déduire sigma.
    // Indice : écrire la grandeur à intégrer en fonction de x seul, puis former sigma avec h, c et k.
    return null;
}

Console.WriteLine("Exercice 2 à compléter.");

// --- cellule 18 ---
// Résoudre le modèle d'ionisation, tracer la fraction ionisée, comparer les deux échelles.
const double n_baryons0 = 2.515e-7;  // cm^-3, densité actuelle de baryons (tableau 2.1, p. 138)
double eta = n_baryons0 / n_gamma0;

// Densité de photons du fond diffus à la température T, en cm^-3.
double densite_photons(double T)
{
    return n_gamma0 * Math.Pow(T / T0, 3);
}

// Inverse du cube de la longueur d'onde thermique de l'électron, en cm^-3.
double concentration_quantique(double T)
{
    double longueur = h / Math.Sqrt(2.0 * Math.PI * m_e * k * T);  // m
    return 1e-6 / Math.Pow(longueur, 3);
}

// Fraction des baryons ionisés dans le modèle, pour une température T en kelvin.
double fraction_ionisee(double T, double rapport, double energie = rydberg)
{
    double s = concentration_quantique(T) * Math.Exp(-energie / (k_eV * T));
    s = s / (rapport * densite_photons(T));
    return 2.0 / (1.0 + Math.Sqrt(1.0 + 4.0 / s));
}

double[] grille = linspace(3000.0, 6000.0, 301);
double[] x_e_grille = new double[grille.Length];
for (int i = 0; i < grille.Length; i++) x_e_grille[i] = fraction_ionisee(grille[i], eta);
for (int i = 1; i < grille.Length; i++) Exige(x_e_grille[i] - x_e_grille[i - 1] > 0.0, "fraction croissante sur la grille");
for (int i = 0; i < grille.Length; i++) Exige(x_e_grille[i] < 1.0, "fraction inférieure à 1 sur la grille");
// L'encadrement de la bissection encadre bien la racine : la fonction y change de signe.
(double encadrement_bas, double encadrement_haut) = (1000.0, 20000.0);
Exige(0.5 - fraction_ionisee(encadrement_bas, eta) > 0.0 && 0.5 - fraction_ionisee(encadrement_haut, eta) < 0.0,
      "l'encadrement encadre la racine");
double T_mi_ionisation = racine_par_bissection(T => 0.5 - fraction_ionisee(T, eta), (encadrement_bas, encadrement_haut));

// Figure 2 (900 x 450), tracée à la main : fraction ionisée contre la température,
// ligne et point de mi-ionisation, flèche de l'échelle de Rydberg, légende en bas à droite.
static string figure_ionisation(double[] abscisses, double[] fraction, double T_mi, double T_rydberg)
{
    const double gauche = 70.0, droite = 875.0, haut = 15.0, bas = 400.0;   // cadre du panneau, en pixels
    const double y_haut = 1.02;                        // limite haute de l'axe vertical
    double x_min = abscisses[0], x_max = abscisses[^1];
    double X(double t) => gauche + (droite - gauche) * (t - x_min) / (x_max - x_min);
    double Y(double x_e) => bas - (bas - haut) * x_e / y_haut;
    double X_frac(double part) => gauche + part * (droite - gauche);   // repère relatif au panneau, de 0 à 1
    double Y_frac(double part) => bas - part * (bas - haut);
    var svg = new StringBuilder();
    svg.Append("<svg xmlns='http://www.w3.org/2000/svg' width='900' height='450' font-family='sans-serif' font-size='12'>\n");
    svg.Append("<rect x='0' y='0' width='900' height='450' fill='#ffffff'/>\n");
    // Graduations de l'axe des températures : tous les 500 K.
    for (int i = 0; i <= 6; i++)
    {
        double t = x_min + 500.0 * i, x = X(t);
        svg.Append($"<line x1='{F(x, "0.##")}' y1='{F(bas, "0.##")}' x2='{F(x, "0.##")}' y2='{F(bas + 6.0, "0.##")}' stroke='#000000'/>\n");
        svg.Append($"<text x='{F(x, "0.##")}' y='{F(bas + 22.0, "0.##")}' text-anchor='middle'>{F(t, "F0")}</text>\n");
    }
    // Graduations de l'axe vertical : tous les 0,2, de 0 à 1.
    for (int i = 0; i <= 5; i++)
    {
        double x_e = 0.2 * i, y = Y(x_e);
        svg.Append($"<line x1='{F(gauche - 6.0, "0.##")}' y1='{F(y, "0.##")}' x2='{F(gauche, "0.##")}' y2='{F(y, "0.##")}' stroke='#000000'/>\n");
        svg.Append($"<text x='{F(gauche - 8.0, "0.##")}' y='{F(y + 4.0, "0.##")}' text-anchor='end'>{F(x_e, "F1")}</text>\n");
    }
    svg.Append($"<rect x='{F(gauche, "0.##")}' y='{F(haut, "0.##")}' width='{F(droite - gauche, "0.##")}' height='{F(bas - haut, "0.##")}' fill='none' stroke='#000000'/>\n");
    // Ligne pointillée x_e = 0,5.
    svg.Append($"<line x1='{F(gauche, "0.##")}' y1='{F(Y(0.5), "0.##")}' x2='{F(droite, "0.##")}' y2='{F(Y(0.5), "0.##")}' stroke='#999999' stroke-width='1.5' stroke-dasharray='1.5,3'/>\n");
    // Courbe.
    var points = new string[abscisses.Length];
    for (int i = 0; i < abscisses.Length; i++)
        points[i] = $"{F(X(abscisses[i]), "0.##")},{F(Y(fraction[i]), "0.##")}";
    svg.Append($"<polyline points='{string.Join(" ", points)}' fill='none' stroke='#1f77b4' stroke-width='1.5'/>\n");
    // Point de mi-ionisation.
    svg.Append($"<circle cx='{F(X(T_mi), "0.##")}' cy='{F(Y(0.5), "0.##")}' r='5' fill='#ff7f0e'/>\n");
    // Flèche : des 0,80 aux 0,99 de la largeur, à 0,90 de la hauteur ; texte aligné sur sa droite.
    double y_fleche = Y_frac(0.90);
    svg.Append($"<line x1='{F(X_frac(0.80), "0.##")}' y1='{F(y_fleche, "0.##")}' x2='{F(X_frac(0.99) - 9.0, "0.##")}' y2='{F(y_fleche, "0.##")}' stroke='#4d4d4d' stroke-width='1.5'/>\n");
    svg.Append($"<path d='M {F(X_frac(0.99), "0.##")} {F(y_fleche, "0.##")} L {F(X_frac(0.99) - 9.0, "0.##")} {F(y_fleche - 4.0, "0.##")} L {F(X_frac(0.99) - 9.0, "0.##")} {F(y_fleche + 4.0, "0.##")} Z' fill='#4d4d4d'/>\n");
    svg.Append($"<text x='{F(X_frac(0.79), "0.##")}' y='{F(y_fleche + 4.0, "0.##")}' text-anchor='end'>échelle de l'énergie de Rydberg : {echappe(espaces(T_rydberg))} K</text>\n");
    // Légende, en bas à droite : le point et son étiquette.
    svg.Append($"<rect x='{F(droite - 215.0, "0.##")}' y='{F(bas - 38.0, "0.##")}' width='208' height='31' fill='#ffffff' fill-opacity='0.8' stroke='#cccccc'/>\n");
    svg.Append($"<circle cx='{F(droite - 205.0, "0.##")}' cy='{F(bas - 22.5, "0.##")}' r='5' fill='#ff7f0e'/>\n");
    svg.Append($"<text x='{F(droite - 194.0, "0.##")}' y='{F(bas - 18.5, "0.##")}'>x_e = 0,5 à {F(T_mi, "F0")} K</text>\n");
    // Noms des axes ; celui de l'axe vertical est lu de bas en haut.
    svg.Append($"<text x='{F((gauche + droite) / 2.0, "0.##")}' y='{F(bas + 45.0, "0.##")}' text-anchor='middle'>Température T (K)</text>\n");
    svg.Append("<text x='22' y='208' text-anchor='middle' transform='rotate(-90 22 208)'>Fraction ionisée x<tspan font-size='9' dy='3'>e</tspan></text>\n");
    svg.Append("</svg>\n");
    return svg.ToString();
}

string svg_ionisation = figure_ionisation(grille, x_e_grille, T_mi_ionisation, T_echelle);
Exige(svg_ionisation.StartsWith("<svg ") && svg_ionisation.EndsWith("</svg>\n"), "figure 2 construite");
// Dans le carnet, la figure s'affiche ici : display(new PlotSvg(svg_ionisation));

Console.WriteLine($"Rapport baryons/photons : eta = {Sci(eta, 3)}, soit {Sci(1.0 / eta, 3)} photons par baryon.");
Console.WriteLine("Fraction ionisée : " + string.Join(" ; ", new[] { 3000.0, 3500.0, 4000.0, 4500.0, 5000.0, 6000.0 }
    .Select(T => $"{F(T, "F0")} K, {F(fraction_ionisee(T, eta), "F4")}")));
Console.WriteLine($"La moitié de l'hydrogène est ionisée à T = {F(T_mi_ionisation, "F1")} K dans ce modèle.");
Console.WriteLine($"À T = {espaces(T_echelle)} K, il reste {Sci(1.0 - fraction_ionisee(T_echelle, eta), 1)} d'atomes.");
Console.WriteLine($"Rapport des deux températures : {espaces(T_echelle)} / {F(T_mi_ionisation, "F1")} = "
    + $"{F(T_echelle / T_mi_ionisation, "F1")}.");
double n_quantique = concentration_quantique(T_mi_ionisation);
double n_baryons = eta * densite_photons(T_mi_ionisation);
double rapport_volumique = n_quantique / n_baryons;
// Seconde voie, sans la forme fermée : à la mi-ionisation, x_e = 1/2 donne x_e^2 / (1 - x_e) = 1/2 dans la loi d'action
// de masse de l'énoncé, donc chi/(k T) = ln(2 n_Q/n_b) — l'égalité imprimée sur la dernière ligne.
Exige(Math.Abs(rydberg / (k_eV * T_mi_ionisation) - Math.Log(2.0 * rapport_volumique)) < 1e-9, "loi d'action de masse à la mi-ionisation");
Console.WriteLine($"À la mi-ionisation : concentration quantique {Sci(n_quantique, 3)} cm^-3 ; "
    + $"baryons {F(n_baryons, "F1")} cm^-3 ; rapport {Sci(rapport_volumique, 3)}.");
Console.WriteLine($"chi/(k T) = {F(rydberg / (k_eV * T_mi_ionisation), "F2")} ; "
    + $"ln(2 n_Q/n_b) = {F(Math.Log(2.0 * rapport_volumique), "F2")}.");

// --- cellule 21 ---
double? temperature_de_mi_ionisation(double rapport, double energie = rydberg)
{
    // TODO étudiant : chercher la température où fraction_ionisee vaut 0,5.
    // Indice : encadrer la racine sur une grille, puis la raffiner par bissection.
    return null;
}

Console.WriteLine("Exercice 3 à compléter.");
