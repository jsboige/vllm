using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

record Fraction(BigInteger N, BigInteger D)
{
    public static Fraction Make(BigInteger n, BigInteger d)
    {
        if (d.IsZero)
        {
            throw new DivideByZeroException();
        }

        if (d.Sign < 0)
        {
            n = -n;
            d = -d;
        }

        var divisor = BigInteger.GreatestCommonDivisor(BigInteger.Abs(n), d);
        return new Fraction(n / divisor, d / divisor);
    }

    public override string ToString()
    {
        if (D == BigInteger.One)
        {
            return N.ToString(CultureInfo.InvariantCulture);
        }

        return $"{N.ToString(CultureInfo.InvariantCulture)}/{D.ToString(CultureInfo.InvariantCulture)}";
    }
}

record FractranResult(List<BigInteger> states, List<int> rule_indices, bool halted)
{
    public int steps => states.Count - 1;
}

static List<Fraction> parse_fractran(string text)
{
    var fractions = new List<Fraction>();
    foreach (string item in text.Split(','))
    {
        string trimmed = item.Trim();
        if (trimmed.Length == 0)
        {
            continue;
        }

        string[] pieces = trimmed.Split('/');
        BigInteger numerator = BigInteger.Parse(pieces[0], CultureInfo.InvariantCulture);
        BigInteger denominator = pieces.Length == 1
            ? BigInteger.One
            : BigInteger.Parse(pieces[1], CultureInfo.InvariantCulture);
        fractions.Add(Fraction.Make(numerator, denominator));
    }

    return fractions;
}

static FractranResult run_fractran(
    IEnumerable<Fraction> fractions,
    BigInteger initial_state,
    int max_steps = 100000)
{
    var rules = fractions.ToList();
    BigInteger state = initial_state;
    var states = new List<BigInteger> { state };
    var rule_indices = new List<int>();

    for (int step = 0; step < max_steps; step++)
    {
        bool applied = false;
        for (int index = 0; index < rules.Count; index++)
        {
            Fraction fraction = rules[index];
            if (state % fraction.D == 0)
            {
                state = state * fraction.N / fraction.D;
                states.Add(state);
                rule_indices.Add(index);
                applied = true;
                break;
            }
        }

        if (!applied)
        {
            return new FractranResult(states, rule_indices, true);
        }
    }

    return new FractranResult(states, rule_indices, false);
}

static int? exact_log_base(BigInteger value, int basis)
{
    if (value <= 0)
    {
        return null;
    }

    if (basis == 2)
    {
        if ((value & (value - 1)) != 0)
        {
            return null;
        }

        int exponent = 0;
        while (value > 1)
        {
            value >>= 1;
            exponent++;
        }

        return exponent;
    }

    int result = 0;
    while (value > 1 && value % basis == 0)
    {
        value /= basis;
        result++;
    }

    return value == 1 ? result : null;
}

static string format_registers(BigInteger state, int[] primes)
{
    var parts = new List<string>();
    foreach (int prime in primes)
    {
        BigInteger working = state;
        int exponent = 0;
        while (working % prime == 0)
        {
            working /= prime;
            exponent++;
        }

        if (exponent > 0)
        {
            parts.Add($"{prime}^{exponent}");
        }
    }

    return parts.Count == 0
        ? state.ToString(CultureInfo.InvariantCulture)
        : string.Join(" * ", parts);
}

static int maximum(IEnumerable<int> values)
{
    return values.DefaultIfEmpty(0).Max();
}

static List<int> extract_powers_of_two(IEnumerable<BigInteger> states)
{
    var extracted = new List<int>();
    foreach (BigInteger state in states)
    {
        int? exponent = exact_log_base(state, 2);
        if (exponent.HasValue)
        {
            extracted.Add(exponent.Value);
        }
    }

    return extracted;
}

static List<int> fibonacci_reference(int count)
{
    int previous = 0;
    int current = 1;
    var sequence = new List<int>();
    for (int index = 0; index < count; index++)
    {
        sequence.Add(current);
        (previous, current) = (current, previous + current);
    }

    return sequence;
}

static bool collatz_atteint_un(long n, int max_pas)
{
    while (n != 1 && max_pas > 0)
    {
        n = n % 2 == 0 ? n / 2 : 3 * n + 1;
        max_pas--;
    }

    return n == 1;
}

static List<int> collatz_reference(int start)
{
    var sequence = new List<int> { start };
    int current = start;
    while (current != 1)
    {
        current = current % 2 == 0 ? current / 2 : 3 * current + 1;
        sequence.Add(current);
    }

    return sequence;
}

static Fraction compile_rule(
    (int register, int amount)[] action,
    (int register, int amount)[] guard,
    int[] primes)
{
    BigInteger Product((int register, int amount)[] terms)
    {
        BigInteger product = BigInteger.One;
        foreach ((int register, int amount) term in terms)
        {
            for (int index = 0; index < term.amount; index++)
            {
                product *= primes[term.register - 1];
            }
        }

        return product;
    }

    return Fraction.Make(Product(action), Product(guard));
}

static string NotationScientifique(double value)
{
    string scientific = value.ToString("0.00E+00", CultureInfo.InvariantCulture);
    int separator = scientific.IndexOf('E');
    string mantissa = scientific[..separator];
    int exponent = int.Parse(scientific[(separator + 1)..], CultureInfo.InvariantCulture);
    string sign = exponent >= 0 ? "+" : "-";
    return mantissa + "e" + sign + Math.Abs(exponent).ToString("00", CultureInfo.InvariantCulture);
}

static BigInteger Pow(int basis, int exponent)
{
    return BigInteger.Pow(new BigInteger(basis), exponent);
}

Console.WriteLine("Interpréteur FRACTRAN prêt.");
var demoProgram = new[] { Fraction.Make(3, 2) };
BigInteger demoTwoInitial = new BigInteger(2);
var demoTwo = run_fractran(demoProgram, demoTwoInitial);
var demoFive = run_fractran(demoProgram, new BigInteger(5));
// Exige : l'application directe de 3/2 à 2 donne 3, tandis que 5 n'est pas divisible par 2.
BigInteger demoTwoExpected = demoTwoInitial * demoProgram[0].N / demoProgram[0].D;
if (!(demoTwo.states[^1] == demoTwoExpected && demoFive.states.Count == 1))
{
    throw new Exception("Contrôle de première fraction applicable échoué");
}
Console.WriteLine($"Première fraction applicable à 2 dans (3/2,) : {string.Join(", ", demoTwo.states)}");
Console.WriteLine($"Première fraction applicable à 5 dans (3/2,) : {string.Join(", ", demoFive.states)}");

var addition_program = parse_fractran("2/3, 2/5");
int a = 2;
int b = 3;
BigInteger initial_state = Pow(3, a) * Pow(5, b);
var addition_result = run_fractran(addition_program, initial_state);
// Exige : décoder l'état final et le comparer à la somme indépendante des deux registres d'entrée.
int? decoded_sum = exact_log_base(addition_result.states[^1], 2);
if (!(addition_result.halted && decoded_sum == a + b))
{
    throw new Exception("Contrôle de somme FRACTRAN échoué");
}
Console.WriteLine($"Entrée : 3^{a} * 5^{b} = {initial_state}");
for (int step = 0; step < addition_result.states.Count; step++)
{
    BigInteger state = addition_result.states[step];
    string fraction = step == 0
        ? "état initial"
        : addition_program[addition_result.rule_indices[step - 1]].ToString();
    Console.WriteLine(
        $"{step,2} | {state,5} | {fraction,-12} | {format_registers(state, new[] { 2, 3, 5 })}");
}

Console.WriteLine($"Arrêt : {addition_result.halted}, étapes : {addition_result.steps}, état final : {addition_result.states[^1]}");
Console.WriteLine($"2^{decoded_sum} = {addition_result.states[^1]}, donc a + b = {decoded_sum}");

#nullable enable
// TODO etudiant : remplacer par une liste contenant une seule Fraction.
List<Fraction>? doubling_program = null;
if (doubling_program is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    var exerciseResult = run_fractran(doubling_program, Pow(3, 4));
    int? exerciseValue = exact_log_base(exerciseResult.states[^1], 2);
    Console.WriteLine($"État final : {exerciseResult.states[^1]}, exposant de 2 : {exerciseValue}");
}

var multiplication_program = parse_fractran(
    "182/55, 17/11, 95/119, 1/17, 11/13, 17/19, 11/3, 1/5");
Console.WriteLine("  a  b | étapes | état final           | attendu");
foreach ((int x, int y) in new[] { (2, 2), (3, 13), (4, 5) })
{
    var multiplication_result = run_fractran(
        multiplication_program,
        Pow(3, x) * Pow(5, y));
    BigInteger expected = Pow(2, x * y);
    // Exige : le logarithme exact en base deux de l'état terminal vaut a*b.
    int? decodedProduct = exact_log_base(multiplication_result.states[^1], 2);
    if (!(multiplication_result.halted && decodedProduct == x * y))
    {
        throw new Exception("Contrôle du produit FRACTRAN échoué");
    }
    Console.WriteLine(
        $"{x,3} {y,3} | {multiplication_result.steps,6} | {multiplication_result.states[^1],20} | {expected}");
}

#nullable enable
// TODO etudiant : liste de trois fractions.
List<Fraction>? triple_addition_program = null;
if (triple_addition_program is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    BigInteger exerciseState = Pow(3, 2) * Pow(5, 4) * Pow(7, 3);
    var exerciseResult = run_fractran(triple_addition_program, exerciseState);
    int? decoded = exact_log_base(exerciseResult.states[^1], 2);
    Console.WriteLine($"Arrêt : {exerciseResult.halted}, exposant final de 2 : {decoded}");
}

var fibonacci_program = parse_fractran(
    "17/65, 133/34, 17/19, 23/17, 2233/69, 23/29, 31/23, " +
    "74/341, 31/37, 41/31, 129/287, 41/43, 13/41, 1/13, 1/3");
var reference = fibonacci_reference(10);
Console.WriteLine("  x | fib(x) | étapes | état final");
for (int x = 1; x <= 10; x++)
{
    var fibonacci_result = run_fractran(fibonacci_program, 78 * Pow(5, x - 1), 10000);
    int? decoded = exact_log_base(fibonacci_result.states[^1], 2);
    // Exige : la suite calculée par la récurrence indépendante valide chaque exposant FRACTRAN.
    if (!(fibonacci_result.halted && decoded == reference[x - 1]))
    {
        throw new Exception("Contrôle de Fibonacci échoué");
    }
    Console.WriteLine($"{x,3} | {decoded,6} | {fibonacci_result.steps,6} | {fibonacci_result.states[^1]}");
}

var collatz_program = parse_fractran(
    "165/14, 11/63, 38/21, 13/7, 34/325, 1/13, " +
    "184/95, 1/19, 7/11, 13/17, 19/23, 1575/4");
foreach (int x in new[] { 3, 6, 7 })
{
    var collatz_result = run_fractran(collatz_program, Pow(2, x));
    List<int> sequence = extract_powers_of_two(collatz_result.states);
    // Exige : une suite de Collatz calculée directement doit coïncider avec les puissances extraites.
    if (!(collatz_result.halted && sequence.SequenceEqual(collatz_reference(x))) )
    {
        throw new Exception("Contrôle de suite Collatz échoué");
    }
    Console.WriteLine($"x={x} : étapes={collatz_result.steps}, suite={string.Join(", ", sequence)}");
}

var collatz_27 = run_fractran(collatz_program, Pow(2, 27), 600000);
List<int> sequence_27 = extract_powers_of_two(collatz_27.states);
List<int> direct_27 = collatz_reference(27);
// Exige : comparer les puissances FRACTRAN aux termes d'une suite Collatz calculée directement.
if (!(collatz_27.halted && sequence_27.SequenceEqual(direct_27)))
{
    throw new Exception("Contrôle Collatz x=27 échoué");
}
Console.WriteLine(
    $"x=27 : étapes={collatz_27.steps}, termes={sequence_27.Count}, maximum={maximum(sequence_27)}, dernier={sequence_27[^1]}");

#nullable enable
// TODO etudiant : liste des termes de la suite pour x=9.
List<int>? collatz_nine_reference = null;
if (collatz_nine_reference is null)
{
    Console.WriteLine("Exercice a completer");
}
else
{
    var fractran_nine = run_fractran(collatz_program, Pow(2, 9));
    List<int> fractran_sequence = extract_powers_of_two(fractran_nine.states);
    Console.WriteLine($"Référence : {string.Join(", ", collatz_nine_reference)}");
    Console.WriteLine($"FRACTRAN : {string.Join(", ", fractran_sequence)}");
}

var p163 = Pow(2, 163);
// Exige : multiplier indépendamment 163 facteurs deux doit reconstruire le résultat de Pow.
BigInteger repeatedProduct = Enumerable.Range(0, 163)
    .Aggregate(BigInteger.One, (product, _) => product * 2);
if (!(p163 == repeatedProduct))
{
    throw new Exception("Contrôle de 2 puissance 163 échoué");
}
Console.WriteLine($"2^163 = {p163}");
Console.WriteLine($"     ({p163.ToString(CultureInfo.InvariantCulture).Length} chiffres : calculable)");
double n_chiffres_niveau2 = (double)p163 * Math.Log10(2);
Console.WriteLine();
Console.WriteLine($"2^(2^163)  a ~ {NotationScientifique(n_chiffres_niveau2)} chiffres  -> non stockable");
Console.WriteLine($"2^2^2^163  a ~ 10^{NotationScientifique(n_chiffres_niveau2)} chiffres  -> inexpressible");

// Exige : les trois quotients sont nuls par comparaison de leurs logarithmes avant toute conversion entière.
double tower_log10 = (double)p163 * Math.Log10(2);
bool towerBoundChecks = new[] { 6, 12, 100 }
    .All(exp => BigInteger.Log(BigInteger.Pow(new BigInteger(10), exp)) < (double)p163 * Math.Log(2));
if (!towerBoundChecks)
{
    throw new Exception("Contrôle logarithmique du minorant échoué");
}
Console.WriteLine($"log10(2^2^2^163) ~ 10^{Math.Log10(tower_log10).ToString("0.0", CultureInfo.InvariantCulture)}");
foreach (int exp in new[] { 6, 12, 100 })
{
    double log10_ratio = exp - tower_log10;
    BigInteger minorant = log10_ratio < 0
        ? BigInteger.Zero
        : new BigInteger(Math.Pow(10, log10_ratio));
    Console.WriteLine($"  N = 10^{exp,3} :  floor(N / 2^2^2^163) = {minorant}");
}

Console.WriteLine("  -> 0 a TOUTE echelle calculable : la borne est asymptotique, pas une mesure.");

long n = 10000;
long converge = Enumerable.Range(1, (int)n)
    .LongCount(value => collatz_atteint_un(value, 10000));
// Exige : comparer le prédicat borné à la longueur d'une suite Collatz calculée directement.
bool allConverge = true;
for (long value = 1; value <= n; value++)
{
    bool measured = collatz_atteint_un(value, 10000);
    bool fromReference = collatz_reference((int)value).Count - 1 <= 10000;
    if (measured != fromReference)
    {
        throw new Exception("Contrôle de mesure Collatz échoué");
    }

    if (!fromReference)
    {
        allConverge = false;
    }
}

if (!(converge == n && allConverge))
{
    throw new Exception("Contrôle de proportion Collatz échoué");
}
Console.WriteLine($"Mesure concrete : {converge}/{n} = {(double)converge / n:F4} des n < {n} atteignent 1");
Console.WriteLine($"  annonce a cette echelle : 0 ;  mesure : {(double)converge / n:F2}");

int[] maxPasValues = { 20, 200, 10000 };
foreach (int max_pas in maxPasValues)
{
    long count = 0;
    foreach (int value in Enumerable.Range(1, (int)n))
    {
        if (collatz_atteint_un(value, max_pas))
        {
            count++;
        }
    }

    // Exige : comparer pour chaque valeur le test borné à la longueur de sa suite directe.
    long secondCount = 0;
    foreach (int value in Enumerable.Range(1, (int)n))
    {
        bool measured = collatz_atteint_un(value, max_pas);
        bool fromReference = collatz_reference(value).Count - 1 <= max_pas;
        if (measured != fromReference)
        {
            throw new Exception("Contrôle de borne Collatz échoué");
        }

        if (fromReference)
        {
            secondCount++;
        }
    }

    if (!(count == secondCount))
    {
        throw new Exception("Contrôle de recomptage Collatz échoué");
    }
    Console.WriteLine(
        $"  max_pas = {max_pas,5} :  {count}/{n} = {(double)count / n:F4} atteignent 1 a temps");
}

Console.WriteLine("  -> la proportion monte avec max_pas : borne temps-finie,");
Console.WriteLine("     ni demonstration de l'annonce, ni preuve de convergence universelle.");

int[] PRIMES = { 2, 3, 5, 7, 11, 13, 17, 19, 23, 29 };
var minsky_addition = new ( (int register, int amount)[] action, (int register, int amount)[] guard )[]
{
    (new[] { (1, 1) }, new[] { (2, 1) }),
    (new[] { (1, 1) }, new[] { (3, 1) })
};
var minsky_multiplication = new ( (int register, int amount)[] action, (int register, int amount)[] guard )[]
{
    (new[] { (1, 1), (4, 1), (6, 1) }, new[] { (3, 1), (5, 1) }),
    (new[] { (7, 1) }, new[] { (5, 1) }),
    (new[] { (3, 1), (8, 1) }, new[] { (4, 1), (7, 1) }),
    (new[] { (1, 0) }, new[] { (7, 1) }),
    (new[] { (5, 1) }, new[] { (6, 1) }),
    (new[] { (7, 1) }, new[] { (8, 1) }),
    (new[] { (5, 1) }, new[] { (2, 1) }),
    (new[] { (1, 0) }, new[] { (3, 1) })
};
var compiled_addition = minsky_addition
    .Select(rule => compile_rule(rule.action, rule.guard, PRIMES))
    .ToList();
var compiled_multiplication = minsky_multiplication
    .Select(rule => compile_rule(rule.action, rule.guard, PRIMES))
    .ToList();
// Exige : les fractions compilées doivent égaler les programmes obtenus indépendamment par parsing.
if (!(compiled_addition.SequenceEqual(addition_program)))
{
    throw new Exception("Contrôle de compilation de l'addition échoué");
}

if (!(compiled_multiplication.SequenceEqual(multiplication_program)))
{
    throw new Exception("Contrôle de compilation de la multiplication échoué");
}
Console.WriteLine($"Addition compilée : {string.Join(", ", compiled_addition)}");
Console.WriteLine($"Multiplication compilée : {string.Join(", ", compiled_multiplication)}");
Console.WriteLine($"Addition identique à la source : {compiled_addition.SequenceEqual(addition_program)}");
Console.WriteLine($"Multiplication identique à la source : {compiled_multiplication.SequenceEqual(multiplication_program)}");
