// --- cellule 5 ---
// Temoin 1 - l'extremal et ses coefficients, n = 1, 2, 3
// Tout est calcule localement : aucune requete reseau a l'execution.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Numerics;
using System.Text;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

// exp(-(1+z^n)/(1-z^n)) : forme de l'abstract de la note et de l'issue.
static Complex extremal_brut(int n, Complex z)
{
    Complex w = Complex.Pow(z, n);
    return Complex.Exp(-(Complex.One + w) / (Complex.One - w));
}

// Krzyz.model n 1 1 z = exp(-(1 - z^n)/(1 + z^n)) : forme de Krzyz/Statement.lean.
static Complex modele_lean(int n, Complex z)
{
    Complex w = Complex.Pow(z, n);
    return Complex.Exp(-(Complex.One - w) / (Complex.One + w));
}

// Coefficients a_0 .. a_K par formule de Cauchy discrete sur le cercle |z| = r.
// f est holomorphe et bornee par 1 dans le disque ; l'erreur d'aliasing est
// majoree par r^(M-K) / (1 - r^M), soit moins de 1e-140 pour r = 0.5, M = 512.
static Complex[] coefficients_taylor(Func<Complex, Complex> f, int K, double r = 0.5, int M = 512)
{
    Complex[] valeurs = new Complex[M];
    for (int j = 0; j < M; j++)
        valeurs[j] = f(r * Complex.Exp(2 * Complex.ImaginaryOne * Math.PI * j / M));
    Complex[] sortie = new Complex[K + 1];
    for (int k = 0; k <= K; k++)
    {
        Complex s = Complex.Zero;
        for (int j = 0; j < M; j++)
            s += valeurs[j] * Complex.Exp(-2 * Complex.ImaginaryOne * Math.PI * j * k / M);
        s /= M;
        sortie[k] = s / Math.Pow(r, k);
    }
    return sortie;
}

// Formatage invariant : meme arrondi que la source, exposant en minuscule, signe, deux chiffres.
static string F(double x, string format) => x.ToString(format, CultureInfo.InvariantCulture);
static string Sci(double x, int decimales)
{
    string brut = x.ToString("0." + new string('0', decimales) + "E+00", CultureInfo.InvariantCulture);
    int i = brut.IndexOf('E');
    int exposant = int.Parse(brut[(i + 1)..], CultureInfo.InvariantCulture);
    return brut[..i] + "e" + (exposant < 0 ? "-" : "+") + Math.Abs(exposant).ToString("00", CultureInfo.InvariantCulture);
}
static void Exige(bool ok, string quoi) { if (!ok) throw new InvalidOperationException("Controle echoue : " + quoi); }

// Seconde route des coefficients : serie entiere. modele_lean(n, z) = e^(-1) * exp(h(z)) avec
// h(z) = 2 * sum_{q >= 1} (-1)^(q-1) z^(n q) ; extremal_brut(n, z) = e^(-1) * exp(-h(z)).
// Les coefficients de exp(h) suivent la recurrence c_m = (1/m) * sum_{j=1..m} j * h_j * c_{m-j}.
static double[] serie_exp(double[] h)
{
    int N = h.Length - 1;
    double[] c = new double[N + 1];
    c[0] = 1.0;
    for (int m = 1; m <= N; m++)
    {
        double s = 0.0;
        for (int j = 1; j <= m; j++) s += j * h[j] * c[m - j];
        c[m] = s / m;
    }
    return c;
}
static double[] coefficients_modele_par_serie(int n, int K, int signe)
{
    double[] h = new double[K + 1];
    for (int q = 1; n * q <= K; q++) h[n * q] = signe * 2.0 * (q % 2 == 1 ? 1.0 : -1.0);
    return serie_exp(h).Select(c => c / Math.E).ToArray();
}
static double coefficient_par_serie(int n, int k, int signe) => coefficients_modele_par_serie(n, k, signe)[k];

double DEUX_SUR_E = 2 / Math.E;
Console.WriteLine("2/e = " + F(DEUX_SUR_E, "F10"));
Console.WriteLine();
string entete = "n".PadLeft(2) + " | " + "a0".PadLeft(13) + " | " + "a_n(extremal_brut)".PadLeft(19) + " | "
    + "|a_n| brut".PadLeft(13) + " | " + "a_n(modele_lean)".PadLeft(16) + " | " + "|a_n| - 2/e".PadLeft(11);
Console.WriteLine(entete);
Console.WriteLine(new string('-', entete.Length));
var resultats = new Dictionary<int, (double a0, Complex an_b, Complex an_l)>();
foreach (int n in new[] { 1, 2, 3 })
{
    Complex[] brut = coefficients_taylor(z => extremal_brut(n, z), n);
    Complex[] lean = coefficients_taylor(z => modele_lean(n, z), n);
    double a0 = lean[0].Real;
    Complex an_b = brut[n], an_l = lean[n];
    resultats[n] = (a0, an_b, an_l);
    Console.WriteLine(n.ToString().PadLeft(2) + " | " + F(a0, "F10").PadLeft(13) + " | " + F(an_b.Real, "F10").PadLeft(19)
        + " | " + F(Complex.Abs(an_b), "F10").PadLeft(13) + " | " + F(an_l.Real, "F10").PadLeft(16)
        + " | " + Sci(Complex.Abs(an_b) - DEUX_SUR_E, 2).PadLeft(11));
}
// Exige : chaque coefficient imprime (a0, a_n des deux formes) est retrouve par la serie entiere,
// sans passer par la somme de Cauchy.
foreach (int n in new[] { 1, 2, 3 })
    Exige(Math.Abs(resultats[n].a0 - coefficient_par_serie(n, 0, 1)) < 1e-12
          && Math.Abs(resultats[n].an_l.Real - coefficient_par_serie(n, n, 1)) < 1e-12
          && Math.Abs(resultats[n].an_b.Real - coefficient_par_serie(n, n, -1)) < 1e-12,
          "coefficients par la serie entiere");

// La rotation d'entree e^{i*pi/n} (dont la puissance n vaut -1) relie les deux formes.
foreach (int n in new[] { 1, 2, 3 })
{
    Complex rot = Complex.Exp(Complex.ImaginaryOne * Math.PI / n);
    Exige(Complex.Abs(Complex.Pow(rot, n) + Complex.One) < 1e-12, "rotation puissance");
    double ecart = new[] { new Complex(0.3, 0), new Complex(0.3, 0.2), new Complex(0, -0.4) }
        .Max(z => Complex.Abs(extremal_brut(n, rot * z) - modele_lean(n, z)));
    Exige(ecart < 1e-12, "rotation d'entree");
    Exige(Math.Abs(Complex.Abs(resultats[n].an_b) - DEUX_SUR_E) < 1e-12, "module du coefficient brut");
    Exige(Math.Abs(resultats[n].a0 - 1 / Math.E) < 1e-12, "terme constant");
}
Console.WriteLine();
Console.WriteLine("rotation d'entree e^{i*pi/n} : extremal_brut(n, e^{i*pi/n} z) == modele_lean(n, z), ecart < 1e-12 (n = 1, 2, 3)");
Console.WriteLine("|a_n(extremal_brut)| == 2/e et a0 == 1/e, ecart < 1e-12 (n = 1, 2, 3)");

// --- cellule 8 ---
// Temoin 2 - le modele satisfait les conditions (a) et (b) du catalogue de 2013
// Sources : MSUV15 (arXiv 1311.7668v3), Theorem 1 (I) ; notre modele_lean de la section 1.

// Evalue sur le modele f_n(z) = exp((z^n - 1)/(z^n + 1)) les conditions (a) et (b)
// de MSUV15, Theorem 1 (I), normalisation (3) (a_0 > 0, a_n > 0).
static (int n, double a0, double an, double a_n_sur_a0, double ecart_a, double zero_intermediaires)
    conditions_sur_le_modele(int n)
{
    Complex[] c = coefficients_taylor(z => modele_lean(n, z), n);
    double a0 = c[0].Real, an = c[n].Real;
    double ecart_a = Math.Abs(an - 2 * a0);
    double zero_intermediaires = 0.0;
    for (int k = 1; k < n; k++) zero_intermediaires = Math.Max(zero_intermediaires, Complex.Abs(c[k]));
    return (n, a0, an, an / a0, ecart_a, zero_intermediaires);
}

string entete2 = "n".PadLeft(2) + " | " + "a0".PadLeft(12) + " | " + "an".PadLeft(12) + " | " + "an/a0".PadLeft(8)
    + " | " + "|an - 2a0|".PadLeft(11) + " | " + "max 1<=k<n |ak|".PadLeft(16) + " | (a)   | (b)";
Console.WriteLine(entete2);
Console.WriteLine(new string('-', entete2.Length));
foreach (int n in new[] { 1, 2, 3 })
{
    var r = conditions_sur_le_modele(n);
    bool ok_a = r.ecart_a < 1e-12;
    bool ok_b = r.zero_intermediaires < 1e-12;
    // Exige : seconde route — les deux nombres stables de la ligne (a0, an) sont ceux du
    // developpement en serie entiere, et le verdict (b) s'y lit aussi : ce developpement a des
    // coefficients nuls aux ordres 1 a n-1.
    double[] serie = coefficients_modele_par_serie(n, n, 1);
    bool zerosParLaSerie = true;
    for (int k = 1; k < n; k++) zerosParLaSerie &= serie[k] == 0.0;
    Exige(Math.Abs(r.a0 - serie[0]) < 1e-12 && Math.Abs(r.an - serie[n]) < 1e-12 && zerosParLaSerie == ok_b,
          "conditions du catalogue par la serie entiere");
    Console.WriteLine(n.ToString().PadLeft(2) + " | " + F(r.a0, "F10").PadLeft(12) + " | " + F(r.an, "F10").PadLeft(12)
        + " | " + F(r.a_n_sur_a0, "F4").PadLeft(8) + " | " + Sci(r.ecart_a, 2).PadLeft(11)
        + " | " + Sci(r.zero_intermediaires, 2).PadLeft(16) + " | " + ok_a.ToString().PadLeft(5)
        + " | " + ok_b.ToString().PadLeft(5));
}

// Sur la forme brute de l'abstract, le coefficient d'ordre n est -2/e : la condition (a)
// est ecrite pour la normalisation (3) du papier (a_n > 0). La rotation d'entree e^{i*pi/n}
// ramene la forme brute a modele_lean (section 1).
Complex[] brut2 = coefficients_taylor(z => extremal_brut(2, z), 2);
Console.WriteLine();
Console.WriteLine("forme brute (n = 2) : a_n / a0 = " + F(brut2[2].Real / brut2[0].Real, "F4") + "  (signe oppose)");
Exige(Math.Abs(conditions_sur_le_modele(1).a_n_sur_a0 - 2) < 1e-12, "condition (a), n = 1");
Exige(Math.Abs(conditions_sur_le_modele(2).a_n_sur_a0 - 2) < 1e-12, "condition (a), n = 2");
Exige(Math.Abs(conditions_sur_le_modele(3).a_n_sur_a0 - 2) < 1e-12, "condition (a), n = 3");
Console.WriteLine("conditions (a) et (b) verificees sur le modele pour n = 1, 2, 3");

// --- cellule 11 ---
// Extraits courts et attribues du depot Mira-Cult/math au commit e2caaf6526f91908b5004162b4100c88d655324d
// (notes/analysis/krzyz/lean). Licence NOASSERTION : citations breves a but pedagogique.
// Donnees figees ; les cellules temoins parsent ces chaines sans reseau.

var STATUTS = new Dictionary<string, (string date, string piece, string etat)>
{
    ["(a) conjecture"] = ("1967-1968", "Krzyz, Ann. Polon. Math. 20, p. 314 ; Oberwolfach Report 06/2001, p. 12", "ouverte depuis 1968"),
    ["(b) catalogue"] = ("2013 (v1) / 2015 (Adv. Math.)", "MSUV15, arXiv 1311.7668v3, Adv. Math. 273 (2015) 716-745", "publie ; conditions equivalentes, pas une preuve"),
    ["(c) preuve revendiquee"] = ("2026-12-13", "Hexagon 2612.01694v1 ; Mira-Cult/math", "revendiquee ; pas de relecture par les pairs connue de nous"),
};

const string EX_STATEMENT = """
# Krzyz/Statement.lean, lignes 3-4, 17-29 et 33-36 (extrait)
public import Mathlib.Analysis.Calculus.IteratedDeriv.Lemmas
public import Mathlib.Analysis.SpecialFunctions.Exp
...
def Admissible (f : ℂ → ℂ) : Prop :=
  DifferentiableOn ℂ f (Metric.ball 0 1) ∧
    ∀ z ∈ Metric.ball (0 : ℂ) 1, 0 < ‖f z‖ ∧ ‖f z‖ < 1

def coeff (n : ℕ) (f : ℂ → ℂ) : ℂ := iteratedDeriv n f 0 / (n.factorial : ℂ)

def model (n : ℕ) (ζ ε z : ℂ) : ℂ :=
  ζ * Complex.exp (-((1 - (ε * z) ^ n) / (1 + (ε * z) ^ n)))

def IsRotation (n : ℕ) (f : ℂ → ℂ) : Prop :=
  ∃ ζ ε : ℂ, ‖ζ‖ = 1 ∧ ‖ε‖ = 1 ∧ Set.EqOn f (model n ζ ε) (Metric.ball 0 1)

def Conjecture : Prop :=
  ∀ n : ℕ, 1 ≤ n → ∀ f, Admissible f →
    ‖coeff n f‖ ≤ 2 / Real.exp 1 ∧
      (‖coeff n f‖ = 2 / Real.exp 1 ↔ IsRotation n f)
""";

const string EX_CONCLUSION = """
# Krzyz/Conclusion.lean, lignes 3-5 et 20-31 (extrait)
public import Krzyz.AtomicJets
public import Krzyz.ClassicalInputs
public import Krzyz.ModelTest
...
theorem classical_attainment {n : ℕ} (hn : 1 ≤ n) : Published.Attainment n :=
  Jet.attainment hn Jet.atomic_jets

theorem classical_representation {n : ℕ} (hn : 1 ≤ n) : Published.Representation n :=
  Jet.representation hn Jet.atomic_jets

theorem krzyz : Conjecture := by
  intro n hn f hf
  exact conclusion_of_phase hn (Jet.exists_extremal hn Jet.atomic_jets)
    (Jet.represents_maxima hn Jet.atomic_jets) (phase_of_period hn (period_construction n)) hf
""";

const string EX_ACTUAL = """
# series/Actual.lean, lignes 1-3, 22-32 et 37-44 (extrait)
import Mathlib.Analysis.Complex.TaylorSeries
import Mathlib.Analysis.Analytic.Uniqueness
import Mathlib.Analysis.SpecialFunctions.ExpDeriv
...
abbrev Disc := {z : ℂ // ‖z‖ < 1}

def Series (a : ℕ → ℂ) (f : Disc → ℂ) : Prop :=
  ∀ z : Disc, Tendsto (fun N : ℕ => ∑ k ∈ Finset.range N, a k * (z.val ^ k))
    atTop (𝓝 (f z))

def Class (weak : Bool) (a : ℕ → ℂ) (f : Disc → ℂ) : Prop :=
  Series a f ∧ ∀ z, f z ≠ 0 ∧ (if weak then ‖f z‖ ≤ 1 else ‖f z‖ < 1)

def exampleFn (n : ℕ) (u v : ℂ) (z : Disc) : ℂ :=
  u * Complex.exp (((v * z.val) ^ n - 1) / ((v * z.val) ^ n + 1))

def ClassicalStatement (weak : Bool) : Prop :=
  ∀ n : ℕ, 0 < n →
    (sSup (Values weak n) = 2 / Real.exp 1 ∧
     IsGreatest (Values weak n) (2 / Real.exp 1)) ∧
    (∀ (a : ℕ → ℂ) (f : Disc → ℂ), Class weak a f →
      ‖a n‖ ≤ 2 / Real.exp 1 ∧
      (‖a n‖ = 2 / Real.exp 1 ↔
        ∃ u v : ℂ, ‖u‖ = 1 ∧ ‖v‖ = 1 ∧ f = exampleFn n u v)) ∧ ...
""";

const string EX_BRIDGE = """
# series/Bridge.lean, lignes 1-2 et 91-94 (extrait)
import Actual
import Krzyz.Conclusion
...
theorem strict_equiv : ClassicalStatement false ↔ Krzyz.Conjecture := port false
theorem sharp_strict : ClassicalStatement false := strict_equiv.mpr Krzyz.krzyz
theorem sharp_closed : ClassicalStatement true := (port true).mpr
  (fun _ hn _ h => Krzyz.closed_bound hn h)
""";

const string EX_BENCHMARK = """
# benchmark/KrzyzConjecture.lean, lignes 19 et 35-44 (extrait)
public import Krzyz.Conclusion
...
namespace Arxiv.«2611.00397»

theorem krzyz_conjecture {f : ℂ → ℂ} (hf : DifferentiableOn ℂ f (Metric.ball 0 1))
    (hbound : ∀ z ∈ Metric.ball (0 : ℂ) 1, ‖f z‖ ≤ 1)
    (hne : ∀ z ∈ Metric.ball (0 : ℂ) 1, f z ≠ 0) {n : ℕ} (hn : 1 ≤ n) :
    ‖iteratedDeriv n f 0‖ / n.factorial ≤ 2 / Real.exp 1 := by
  have h : Krzyz.Published.Class f :=
    ⟨hf, fun z hz => ⟨norm_pos_iff.mpr (hne z hz), hbound z hz⟩⟩
  simpa only [Krzyz.coeff, norm_div, Complex.norm_natCast] using
    (Krzyz.closed_bound hn h).1
""";

const string EX_PUBLISHED = """
# Krzyz/Published.lean, lignes 19-35 (extrait)
def Class (f : ℂ → ℂ) : Prop :=
  DifferentiableOn ℂ f (Metric.ball 0 1) ∧
    ∀ z ∈ Metric.ball (0 : ℂ) 1, 0 < ‖f z‖ ∧ ‖f z‖ ≤ 1

def Attainment (n : ℕ) : Prop :=
  ∃ f, Class f ∧ ∀ g, Class g → ‖coeff n g‖ ≤ ‖coeff n f‖

def Representation (n : ℕ) : Prop :=
  ∀ f, Class f → f 0 = (‖f 0‖ : ℂ) →
    (∀ g, Class g → g 0 = (‖g 0‖ : ℂ) → (coeff n g).re ≤ (coeff n f).re) →
    ∃ k, 1 ≤ k ∧ k ≤ n ∧ ∃ (α : Fin k → ℂ) (r : Fin k → ℝ),
      (∀ j, ‖α j‖ = 1) ∧ (∀ j, 0 < r j) ∧
      ∀ z ∈ Metric.ball (0 : ℂ) 1, f z = Complex.exp
        (∑ j, (r j : ℂ) * ((α j * z + 1) / (α j * z - 1)))
""";

const string EX_CLASSICAL = """
# Krzyz/ClassicalInputs.lean, lignes 17-18, 25 et 38-40 (extrait condense)
theorem representation {n : ℕ} (hn : 1 ≤ n) (hj : AtomicJets) :
    Published.Representation n := by
  ...
  obtain ⟨c, hc, hpow⟩ := unit_nth_root (w := -1) hn (by simp)
  ...
  let v := fun z => f (c * z)
  have hv : coeff n v = -coeff n f := by
    rw [show v = (fun z => f (c * z)) from rfl, coeff_scale ha.1 hc.le, hpow, neg_one_mul]
  ...
""";

// Longueur comme len() en Python : nombre de caracteres (points de code Unicode), pas d'unites UTF-16.
static int Longueur(string texte) => texte.EnumerateRunes().Count();
Console.WriteLine("extraits figes : " + Longueur(EX_STATEMENT) + " + " + Longueur(EX_CONCLUSION) + " + "
    + Longueur(EX_ACTUAL) + " + " + Longueur(EX_BRIDGE) + " + " + Longueur(EX_BENCHMARK) + " + "
    + Longueur(EX_PUBLISHED) + " + " + Longueur(EX_CLASSICAL) + " caracteres");
Console.WriteLine("statuts figes : " + string.Join(", ", STATUTS.Keys));
// Exige : seconde route des longueurs imprimees — le meme nombre de caracteres est recompte par
// l'encodage UTF-32, qui porte chaque caractere sur quatre octets.
Exige(Encoding.UTF32.GetByteCount(EX_STATEMENT) == 4 * Longueur(EX_STATEMENT)
      && Encoding.UTF32.GetByteCount(EX_CONCLUSION) == 4 * Longueur(EX_CONCLUSION)
      && Encoding.UTF32.GetByteCount(EX_ACTUAL) == 4 * Longueur(EX_ACTUAL)
      && Encoding.UTF32.GetByteCount(EX_BRIDGE) == 4 * Longueur(EX_BRIDGE)
      && Encoding.UTF32.GetByteCount(EX_BENCHMARK) == 4 * Longueur(EX_BENCHMARK)
      && Encoding.UTF32.GetByteCount(EX_PUBLISHED) == 4 * Longueur(EX_PUBLISHED)
      && Encoding.UTF32.GetByteCount(EX_CLASSICAL) == 4 * Longueur(EX_CLASSICAL),
      "longueurs recomptees par l'encodage UTF-32");

// --- cellule 12 ---
// Temoin 3 - trois lectures de la meme conclusion : structure des extraits
// Les extraits sont courts, attribues (fichier + commit + lignes) dans la cellule precedente.

static List<string> imports_du_bloc(string extrait) => extrait.Replace("\r\n", "\n").Split('\n')
    .Select(ligne => ligne.Trim())
    .Where(ligne => ligne.StartsWith("import ", StringComparison.Ordinal) || ligne.StartsWith("public import ", StringComparison.Ordinal))
    .ToList();

// 1. La formulation en series n'importe que Mathlib ; le pont, lui, importe aussi Krzyz.Conclusion.
List<string> imp_statement = imports_du_bloc(EX_STATEMENT);
List<string> imp_conclusion = imports_du_bloc(EX_CONCLUSION);
List<string> imp_actual = imports_du_bloc(EX_ACTUAL);
List<string> imp_bridge = imports_du_bloc(EX_BRIDGE);
List<string> imp_benchmark = imports_du_bloc(EX_BENCHMARK);
Exige(imp_actual.Count == 3 && imp_actual.All(l => l.StartsWith("import Mathlib.", StringComparison.Ordinal)), "imports d'Actual.lean");
Exige(imp_bridge.SequenceEqual(new[] { "import Actual", "import Krzyz.Conclusion" }), "imports de Bridge.lean");
Exige(imp_benchmark.SequenceEqual(new[] { "public import Krzyz.Conclusion" }), "imports du benchmark");
Exige(imp_conclusion.All(l => l.StartsWith("public import Krzyz.", StringComparison.Ordinal)), "imports de Conclusion.lean");
Exige(imp_statement.All(l => l.StartsWith("public import Mathlib.", StringComparison.Ordinal)), "imports de Statement.lean");

// 2. Le theoreme complet : domaine strict, et classification d'egalite.
Exige(EX_STATEMENT.Contains("iteratedDeriv n f 0 / (n.factorial : ℂ)"), "coefficient normalise");
Exige(EX_STATEMENT.Contains("0 < ‖f z‖ ∧ ‖f z‖ < 1"), "domaine strict");
Exige(EX_STATEMENT.Contains("‖coeff n f‖ = 2 / Real.exp 1 ↔ IsRotation n f"), "classification d'egalite");
Exige(EX_CONCLUSION.Contains("theorem krzyz : Conjecture"), "theorem krzyz");

// 3. L'adaptateur : borne seule, contrainte non-stricte, aucun cas d'egalite.
Exige(EX_BENCHMARK.Contains("‖f z‖ ≤ 1"), "borne non stricte du benchmark");
Exige(EX_BENCHMARK.Contains("f z ≠ 0"), "absence de zero dans le benchmark");
Exige(!EX_BENCHMARK.Contains("IsRotation"), "pas de cas d'egalite dans le benchmark");
Exige(EX_BENCHMARK.Contains("‖iteratedDeriv n f 0‖ / n.factorial ≤ 2 / Real.exp 1"), "borne du benchmark");

// 4. L'enonce en series : la classe depend d'un drapeau weak (strict / non strict),
//    et c'est le pont qui relie ClassicalStatement a Krzyz.Conjecture.
Exige(EX_ACTUAL.Contains("if weak then ‖f z‖ ≤ 1 else ‖f z‖ < 1"), "drapeau weak");
Exige(EX_BRIDGE.Contains("strict_equiv : ClassicalStatement false ↔ Krzyz.Conjecture"), "pont Bridge");

// Exige : seconde route des listes imprimees — conservation du mot-cle : dans le texte brut de
// chaque extrait, "import " survient autant de fois que la liste relevee a de lignes (une ligne
// "public import X" en contient une), et "public import " autant de fois que la liste a de lignes
// publiques. Un decoupage qui oublerait ou doublerait une ligne rompt l'egalite.
static int Occurrences(string texte, string motif)
{
    int n = 0;
    for (int i = texte.IndexOf(motif, StringComparison.Ordinal); i >= 0; i = texte.IndexOf(motif, i + 1, StringComparison.Ordinal)) n++;
    return n;
}
Exige(Occurrences(EX_STATEMENT, "import ") == imp_statement.Count
      && Occurrences(EX_CONCLUSION, "import ") == imp_conclusion.Count
      && Occurrences(EX_ACTUAL, "import ") == imp_actual.Count
      && Occurrences(EX_BRIDGE, "import ") == imp_bridge.Count
      && Occurrences(EX_BENCHMARK, "import ") == imp_benchmark.Count
      && Occurrences(EX_STATEMENT, "public import ") == imp_statement.Count(l => l.StartsWith("public ", StringComparison.Ordinal))
      && Occurrences(EX_CONCLUSION, "public import ") == imp_conclusion.Count(l => l.StartsWith("public ", StringComparison.Ordinal))
      && Occurrences(EX_BENCHMARK, "public import ") == imp_benchmark.Count(l => l.StartsWith("public ", StringComparison.Ordinal)),
      "nombre d'imports recompte sur le texte brut");

Console.WriteLine("Lecture 1 - theoreme complet : Krzyz/Statement.lean + Krzyz/Conclusion.lean#L28");
Console.WriteLine("  imports Statement : [" + string.Join(", ", imp_statement) + "]");
Console.WriteLine("  imports Conclusion : [" + string.Join(", ", imp_conclusion) + "]");
Console.WriteLine("  domaine strict 0 < ||f|| < 1 ; egalite ssi IsRotation ; closed_bound couvre la borne non-stricte.");
Console.WriteLine();
Console.WriteLine("Lecture 2 - enonces en series : series/Actual.lean + series/Bridge.lean");
Console.WriteLine("  Actual.lean importe " + imp_actual.Count + " modules, tous Mathlib : [" + string.Join(", ", imp_actual) + "]");
Console.WriteLine("  Bridge.lean importe [" + string.Join(", ", imp_bridge) + "] et porte strict_equiv / sharp_strict / sharp_closed.");
Console.WriteLine();
Console.WriteLine("Lecture 3 - adaptateur Formal Conjectures : benchmark/KrzyzConjecture.lean");
Console.WriteLine("  importe [" + string.Join(", ", imp_benchmark) + "] ; en-tete Arxiv.«2611.00397».krzyz_conjecture");
Console.WriteLine("  borne seule, ||f|| <= 1, pas de cas d'egalite.");
Console.WriteLine();
Console.WriteLine("Toutes les verifications structurelles sur les extraits sont passees.");

// --- cellule 15 ---
// Temoin 4 - le pont Published / ClassicalInputs : conventions et signes
// (a) Identite de convention entre l'equation (4) de MSUV15 et la formule (2) de la note.
//     MSUV15 (4) : (alpha z + 1)/(alpha z - 1), |alpha| = 1.
//     Note (2)   : f = exp(-sum_j m_j (x_j + z)/(x_j - z)), x_j = e^{i theta_j} = 1/alpha_j.
//     Avec alpha = 1/x = conj(x) : (alpha z + 1)/(alpha z - 1) = -(x + z)/(x - z).
foreach (double theta in new[] { 0.0, 0.7, 2.1, -1.3 })
{
    Complex x = Complex.Exp(Complex.ImaginaryOne * theta);
    Complex alpha = Complex.One / x;
    foreach (Complex z in new[] { new Complex(0.3, 0.1), new Complex(-0.4, 0.2) })
    {
        Complex gauche = (alpha * z + 1) / (alpha * z - 1);
        Complex droite = -(x + z) / (x - z);
        Exige(Complex.Abs(gauche - droite) < 1e-12, "identite de convention");
    }
}
// Exige : seconde route — une application de Moebius est determinee par ses images en trois points.
// (1) Le membre de MSUV15 preserve le birapport (la propriete caracteristique des applications de
//     Moebius) ; (2) en 0, -x et i*x il prend les valeurs -1, 0 et -i, qui sont aussi celles du
//     membre de la note. Deux telles applications egaux en trois points sont egales partout.
static Complex Birapport(Complex a, Complex b, Complex c, Complex d) => (a - c) * (b - d) / ((a - d) * (b - c));
foreach (double theta in new[] { 0.0, 0.7, 2.1, -1.3 })
{
    Complex x = Complex.Exp(Complex.ImaginaryOne * theta);
    Complex alpha = Complex.One / x;
    Complex[] points = { new Complex(0.3, 0.1), new Complex(-0.4, 0.2), new Complex(0.2, -0.5), new Complex(-0.1, -0.1) };
    Complex[] images = points.Select(z => (alpha * z + 1) / (alpha * z - 1)).ToArray();
    Complex[] membresNote = { Complex.Zero, -x, Complex.ImaginaryOne * x };
    Exige(Complex.Abs(Birapport(images[0], images[1], images[2], images[3])
                      - Birapport(points[0], points[1], points[2], points[3])) < 1e-12
          && Complex.Abs((alpha * membresNote[0] + 1) / (alpha * membresNote[0] - 1) + Complex.One) < 1e-12
          && Complex.Abs((alpha * membresNote[1] + 1) / (alpha * membresNote[1] - 1)) < 1e-12
          && Complex.Abs((alpha * membresNote[2] + 1) / (alpha * membresNote[2] - 1) + Complex.ImaginaryOne) < 1e-12
          && Complex.Abs(-(x + membresNote[0]) / (x - membresNote[0]) + Complex.One) < 1e-12
          && Complex.Abs(-(x + membresNote[1]) / (x - membresNote[1])) < 1e-12
          && Complex.Abs(-(x + membresNote[2]) / (x - membresNote[2]) + Complex.ImaginaryOne) < 1e-12,
          "trois images communes, birapport preserve");
}

// (b) Ce que les extraits du pont nomment.
Exige(EX_PUBLISHED.Contains("(α j * z + 1) / (α j * z - 1)"), "noeuds de la representation");
Exige(EX_PUBLISHED.Contains("def Representation (n : ℕ) : Prop :="), "Representation");
Exige(EX_PUBLISHED.Contains("0 < ‖f z‖ ∧ ‖f z‖ ≤ 1"), "classe non stricte de Published");
Exige(EX_CLASSICAL.Contains("unit_nth_root (w := -1)"), "rotation de ClassicalInputs");
Exige(EX_CLASSICAL.Contains("coeff n v = -coeff n f"), "signe du coefficient tourne");
Exige(EX_CONCLUSION.Contains("classical_attainment"), "classical_attainment");
Exige(EX_CONCLUSION.Contains("classical_representation"), "classical_representation");

Console.WriteLine("Identite de convention verifiee sur 4 angles x 2 points :");
Console.WriteLine("  (alpha z + 1)/(alpha z - 1) = -(x + z)/(x - z), alpha = 1/x, |x| = 1");
Console.WriteLine("Published.lean : Class (<= 1, non strict), Attainment = (1), Representation = (4) avec (alpha z + 1)/(alpha z - 1).");
Console.WriteLine("ClassicalInputs.lean : theorem representation ... : Published.Representation n ;");
Console.WriteLine("  rotation par unit_nth_root (w := -1) ; coeff n v = -coeff n f.");
Console.WriteLine("Conclusion.lean : classical_attainment et classical_representation portent les deux enonces.");

// --- cellule 19 ---
// Exercice 1 - conditions du catalogue pour un n quelconque
// TODO etudiant : implementer verifier_extremal(n), puis l'evaluer pour n = 1, 2, 3, 4.
Console.WriteLine("Exercice a completer");

// --- cellule 21 ---
// Exercice 2 - classer quatre affirmations parmi les trois statuts
// TODO etudiant : implementer statut(affirmation) a partir de STATUTS, tester les quatre phrases.
Console.WriteLine("Exercice a completer");

// --- cellule 23 ---
// Exercice 3 - lire les trois lectures dans les extraits
// TODO etudiant : implementer profil_lecture(nom) pour "theoreme", "series" et "benchmark".
Console.WriteLine("Exercice a completer");
