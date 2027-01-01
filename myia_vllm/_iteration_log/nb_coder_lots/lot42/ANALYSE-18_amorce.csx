#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Numerics;
using System.Linq;
using System.Text;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;
Console.OutputEncoding = Encoding.UTF8;

readonly struct Fraction : IComparable<Fraction>, IEquatable<Fraction>
{
    public readonly BigInteger Num;
    public readonly BigInteger Den;

    public Fraction(BigInteger num, BigInteger den)
    {
        if (den.IsZero)
        {
            throw new DivideByZeroException();
        }

        if (den.Sign < 0)
        {
            num = -num;
            den = -den;
        }

        var gcd = BigInteger.GreatestCommonDivisor(BigInteger.Abs(num), den);
        Num = num / gcd;
        Den = den / gcd;
    }

    public Fraction(long n) : this(new BigInteger(n), BigInteger.One) { }

    public static Fraction Of(long n, long d) => new Fraction(n, d);
    public static Fraction operator +(Fraction a, Fraction b) => new Fraction(a.Num * b.Den + b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator -(Fraction a, Fraction b) => new Fraction(a.Num * b.Den - b.Num * a.Den, a.Den * b.Den);
    public static Fraction operator -(Fraction a) => new Fraction(-a.Num, a.Den);
    public static Fraction operator *(Fraction a, Fraction b) => new Fraction(a.Num * b.Num, a.Den * b.Den);
    public static Fraction operator /(Fraction a, Fraction b) => new Fraction(a.Num * b.Den, a.Den * b.Num);
    public static bool operator <(Fraction a, Fraction b) => a.Num * b.Den < b.Num * a.Den;
    public static bool operator >(Fraction a, Fraction b) => a.Num * b.Den > b.Num * a.Den;
    public static bool operator <=(Fraction a, Fraction b) => !(a > b);
    public static bool operator >=(Fraction a, Fraction b) => !(a < b);
    public static bool operator ==(Fraction a, Fraction b) => a.Equals(b);
    public static bool operator !=(Fraction a, Fraction b) => !a.Equals(b);

    public int CompareTo(Fraction other) => (Num * other.Den).CompareTo(other.Num * Den);
    public bool Equals(Fraction other) => Num == other.Num && Den == other.Den;
    public override bool Equals(object? value) => value is Fraction fraction && Equals(fraction);
    public override int GetHashCode() => HashCode.Combine(Num, Den);

    public override string ToString()
    {
        if (Den.IsOne)
        {
            return Num.ToString(CultureInfo.InvariantCulture);
        }

        return $"{Num.ToString(CultureInfo.InvariantCulture)}/{Den.ToString(CultureInfo.InvariantCulture)}";
    }

    static Fraction ExactDouble(double value)
    {
        if (value == 0)
        {
            return new Fraction(0);
        }

        long bits = BitConverter.DoubleToInt64Bits(value);
        bool negative = bits < 0;
        int exponent = (int)((bits >> 52) & 0x7ff);
        long mantissa = bits & 0x000fffffffffffffL;
        if (exponent == 0)
        {
            exponent = 1 - 1023 - 52;
        }
        else
        {
            mantissa |= 1L << 52;
            exponent = exponent - 1023 - 52;
        }

        BigInteger numerator = new BigInteger(mantissa);
        BigInteger denominator = BigInteger.One;
        if (exponent >= 0)
        {
            numerator <<= exponent;
        }
        else
        {
            denominator <<= -exponent;
        }

        return new Fraction(negative ? -numerator : numerator, denominator);
    }

    public double ToDouble()
    {
        double estimate = (double)Num / (double)Den;
        if (double.IsInfinity(estimate))
        {
            return estimate;
        }

        var candidates = new[] { estimate, Math.BitDecrement(estimate), Math.BitIncrement(estimate) };
        double best = estimate;
        Fraction bestDistance = Abs(this - ExactDouble(estimate));
        foreach (double candidate in candidates.Skip(1))
        {
            Fraction distance = Abs(this - ExactDouble(candidate));
            int comparison = distance.CompareTo(bestDistance);
            bool evenTie = comparison == 0 && (BitConverter.DoubleToInt64Bits(candidate) & 1) == 0;
            if (comparison < 0 || evenTie)
            {
                best = candidate;
                bestDistance = distance;
            }
        }

        return best;
    }

    static Fraction Abs(Fraction value) => value.Num.Sign < 0 ? -value : value;
}

static List<Fraction> LegendreValues(int n, Fraction t)
{
    if (n < 0)
    {
        throw new ArgumentOutOfRangeException(nameof(n));
    }

    var values = new List<Fraction> { new Fraction(1) };
    if (n == 0)
    {
        return values;
    }

    values.Add(t);
    for (int k = 1; k < n; k++)
    {
        Fraction next = (new Fraction(2L * k + 1) * t * values[k] - new Fraction(k) * values[k - 1]) / new Fraction(k + 1);
        values.Add(next);
    }

    return values;
}

static BigInteger Factorial(int n)
{
    BigInteger result = BigInteger.One;
    for (int k = 2; k <= n; k++)
    {
        result *= k;
    }

    return result;
}

static Fraction LegendreExplicit(int n, Fraction t)
{
    Fraction total = new Fraction(0);
    for (int m = 0; m <= n / 2; m++)
    {
        BigInteger numerator = Factorial(2 * n - 2 * m);
        BigInteger denominator = BigInteger.Pow(new BigInteger(2), n) * Factorial(m) * Factorial(n - m) * Factorial(n - 2 * m);
        Fraction term = new Fraction(numerator, denominator);
        for (int power = 0; power < n - 2 * m; power++)
        {
            term *= t;
        }

        total += m % 2 == 0 ? term : -term;
    }

    return total;
}

static Fraction TruncatedKernel(int n, Fraction r, Fraction t)
{
    List<Fraction> polynomials = LegendreValues(n, t);
    Fraction total = new Fraction(0);
    Fraction power = new Fraction(1);
    for (int k = 0; k <= n; k++)
    {
        total += new Fraction(2L * k + 1) * power * polynomials[k];
        power *= r;
    }

    return total;
}

static Fraction AntipodalSecondDerivative(int n, Fraction r)
{
    Fraction total = new Fraction(0);
    Fraction power = r;
    for (int k = 1; k <= n; k++)
    {
        long sign = k % 2 == 1 ? 1 : -1;
        total += Fraction.Of(sign * k * (k + 1) * (2L * k + 1), 2) * power;
        power *= r;
    }

    return total;
}

static Fraction AntipodalRatio(int n, Fraction r) => Fraction.Of((n + 1L) * (n + 2) * (2L * n + 3), n * (n + 1L) * (2L * n + 1)) * r;
static Fraction RatioBound(int n) => Fraction.Of(n * (2L * n + 1), (2L * n + 3) * (n + 2L));
static double TheoreticalRadius(int n) => 1.0 - 2.0 * Math.Log(2.0 * (n + 1.0)) / (n + 1.0);

static List<Fraction> DerivativeValues(int n, Fraction t)
{
    var values = new List<Fraction> { new Fraction(0) };
    if (n == 0)
    {
        return values;
    }

    values.Add(new Fraction(1));
    for (int k = 1; k < n; k++)
    {
        Fraction next = (new Fraction(2L * k + 1) * (values[k] * t + LegendreValues(k, t)[k]) - new Fraction(k) * values[k - 1]) / new Fraction(k + 1);
        values.Add(next);
    }

    return values;
}

static List<Fraction> DerivativeValuesFromIdentity(int n, Fraction t)
{
    List<Fraction> polynomials = LegendreValues(n, t);
    var values = new List<Fraction> { new Fraction(0) };
    for (int k = 1; k <= n; k++)
    {
        values.Add(new Fraction(k) * (t * polynomials[k] - polynomials[k - 1]) / (t * t - new Fraction(1)));
    }

    return values;
}

static Fraction KernelDerivativeT(int n, Fraction r, Fraction t, List<Fraction> derivatives)
{
    Fraction total = new Fraction(0);
    Fraction power = new Fraction(1);
    for (int k = 0; k <= n; k++)
    {
        total += new Fraction(2L * k + 1) * power * derivatives[k];
        power *= r;
    }

    return total;
}

static BigInteger FloorDiv(BigInteger numerator, BigInteger denominator)
{
    BigInteger quotient = BigInteger.DivRem(numerator, denominator, out BigInteger remainder);
    if (!remainder.IsZero && remainder.Sign != denominator.Sign)
    {
        quotient--;
    }

    return quotient;
}

static Fraction Abs(Fraction value) => value.Num.Sign < 0 ? -value : value;

static Fraction LimitDenominator(Fraction value, BigInteger maxDenominator)
{
    if (value.Den <= maxDenominator)
    {
        return value;
    }

    BigInteger numerator = value.Num;
    BigInteger denominator = value.Den;
    BigInteger p0 = 0, q0 = 1, p1 = 1, q1 = 0;
    while (true)
    {
        BigInteger a = FloorDiv(numerator, denominator);
        BigInteger q2 = q0 + a * q1;
        if (q2 > maxDenominator)
        {
            break;
        }

        BigInteger p2 = p0 + a * p1;
        p0 = p1;
        p1 = p2;
        q0 = q1;
        q1 = q2;
        BigInteger remainder = numerator - a * denominator;
        numerator = denominator;
        denominator = remainder;
    }

    BigInteger k = (maxDenominator - q0) / q1;
    var bound1 = new Fraction(p0 + k * p1, q0 + k * q1);
    var bound2 = new Fraction(p1, q1);
    return Abs(value - bound2).CompareTo(Abs(value - bound1)) <= 0 ? bound2 : bound1;
}

static Fraction FromDouble(double value)
{
    long bits = BitConverter.DoubleToInt64Bits(value);
    bool negative = bits < 0;
    int exponent = (int)((bits >> 52) & 0x7ff);
    long mantissa = bits & 0x000fffffffffffffL;
    if (exponent == 0)
    {
        exponent = 1 - 1023 - 52;
    }
    else
    {
        mantissa |= 1L << 52;
        exponent = exponent - 1023 - 52;
    }

    BigInteger numerator = mantissa;
    BigInteger denominator = BigInteger.One;
    if (exponent >= 0)
    {
        numerator <<= exponent;
    }
    else
    {
        denominator <<= -exponent;
    }

    return new Fraction(negative ? -numerator : numerator, denominator);
}

static double ReferenceRound(Fraction value)
{
    bool negative = value.Num.Sign < 0;
    Fraction magnitude = Abs(value);
    ulong lowerBits = 0;
    ulong upperBits = 0x4000000000000000UL; // positive double 2.0; this corpus lies in [-2, 2]
    while (upperBits - lowerBits > 1)
    {
        ulong middleBits = lowerBits + (upperBits - lowerBits) / 2;
        double middle = BitConverter.Int64BitsToDouble((long)middleBits);
        if (FromDouble(middle) <= magnitude)
        {
            lowerBits = middleBits;
        }
        else
        {
            upperBits = middleBits;
        }
    }

    double lower = BitConverter.Int64BitsToDouble((long)lowerBits);
    double upper = BitConverter.Int64BitsToDouble((long)upperBits);
    Fraction lowerDistance = Abs(magnitude - FromDouble(lower));
    Fraction upperDistance = Abs(magnitude - FromDouble(upper));
    int comparison = lowerDistance.CompareTo(upperDistance);
    double rounded = comparison < 0 ? lower : comparison > 0 ? upper : (lowerBits & 1) == 0 ? lower : upper;
    return negative ? -rounded : rounded;
}

// 500 fractions checked against a separate exact binary-search rounding route.
for (int i = 1; i <= 500; i++)
{
    Fraction sample = Fraction.Of((i % 31) - 15, 17L * i + 1);
    long observedBits = BitConverter.DoubleToInt64Bits(sample.ToDouble());
    long referenceBits = BitConverter.DoubleToInt64Bits(ReferenceRound(sample));
    if (observedBits != referenceBits)
    {
        throw new Exception($"Arrondi rationnel incorrect au témoin {i}");
    }
}

// TODO etudiant : calculer le seuil, le rayon et l'écart, puis rendre null.
object? verifier_ecart(int n) => null;
// TODO etudiant : comparer exactement les deux noyaux puis rendre null.
object? comparer_valeurs() => null;
// TODO etudiant : choisir un rayon admissible, calculer les valeurs puis rendre null.
object? temoin_dans_le_rayon() => null;

// Exige : la récurrence de Bonnet et la formule polynomiale explicite donnent les mêmes P_k.
var ps = LegendreValues(5, Fraction.Of(1, 4));
for (int k = 0; k <= 5; k++)
{
    if (ps[k] != LegendreExplicit(k, Fraction.Of(1, 4)))
    {
        throw new Exception("Contrôle explicite de Legendre échoué");
    }
}

Console.WriteLine("P_0(1/4),...,P_5(1/4) = " + string.Join(", ", ps));
Console.WriteLine("K_5(1/4, -1) = " + TruncatedKernel(5, Fraction.Of(1, 4), Fraction.Of(-1, 1)));

// Exige : la récurrence dérivée et la forme alternée donnent la même courbure.
Fraction rLocal = Fraction.Of(1, 4);
Fraction second = AntipodalSecondDerivative(5, rLocal);
Fraction ratio = AntipodalRatio(1, rLocal);
List<Fraction> derivativesAtMinusOne = DerivativeValues(5, Fraction.Of(-1, 1));
Fraction secondRoute = new Fraction(0);
Fraction localPower = rLocal;
for (int k = 1; k <= 5; k++)
{
    secondRoute += new Fraction(2L * k + 1) * localPower * derivativesAtMinusOne[k];
    localPower *= rLocal;
}

if (second != secondRoute || second.Num.Sign <= 0 || ratio <= new Fraction(1))
{
    throw new Exception("Contrôle local échoué");
}

Console.WriteLine($"N=5, r=1/4 : K''(π) = {second}  > 0");
Console.WriteLine($"a_2/a_1 = {ratio}  > 1");

// Exige : la formule des bornes et l'inverse du ratio adjacent à r=1 définissent B_1.
Fraction b = RatioBound(1);
Fraction bFromAdjacentRatio = new Fraction(1) / AntipodalRatio(1, new Fraction(1));
double r5 = TheoreticalRadius(5);
double r6 = TheoreticalRadius(6);
double r7 = TheoreticalRadius(7);
if (b != bFromAdjacentRatio || !(r5 < b.ToDouble() && r6 > b.ToDouble() && r7 > b.ToDouble()))
{
    throw new Exception("Contrôle du rayon échoué");
}

Console.WriteLine("B_1 = " + b);
Console.WriteLine($"r_5 = {r5.ToString("F12", CultureInfo.InvariantCulture)}");
Console.WriteLine($"r_6 = {r6.ToString("F12", CultureInfo.InvariantCulture)}");
Console.WriteLine($"r_7 = {r7.ToString("F12", CultureInfo.InvariantCulture)}");
Console.WriteLine($"r_7 - B_1 = {(r7 - b.ToDouble()).ToString("F12", CultureInfo.InvariantCulture)}");

// Exige : somme fermée P_k(-1)=(-1)^k et récurrence coïncident ; l'intérieur est plus bas.
Fraction rGlobal = Fraction.Of(19, 20);
Fraction valueInterior = TruncatedKernel(7, rGlobal, Fraction.Of(4, 5));
Fraction valueAntipodal = TruncatedKernel(7, rGlobal, Fraction.Of(-1, 1));
Fraction secondGlobal = AntipodalSecondDerivative(7, rGlobal);
Fraction closedAntipodal = new Fraction(0);
Fraction globalPower = new Fraction(1);
for (int k = 0; k <= 7; k++)
{
    closedAntipodal += new Fraction(2L * k + 1) * globalPower * new Fraction(k % 2 == 0 ? 1 : -1);
    globalPower *= rGlobal;
}

if (valueAntipodal != closedAntipodal || !(valueInterior < valueAntipodal) || secondGlobal.Num.Sign <= 0)
{
    throw new Exception("Contrôle du minimum échoué");
}

Console.WriteLine($"K_7(19/20, 4/5) = {valueInterior}");
Console.WriteLine($"K_7(19/20, -1) = {valueAntipodal}");
Console.WriteLine($"K''_7(19/20, π) = {secondGlobal}  > 0");

// Exige : Bonnet dérivé et identité des dérivées donnent le même résidu en t_root.
Fraction rCritical = Fraction.Of(3, 4);
double lo = 0;
double hi = 0;
bool bracketFound = false;
for (int i = -1000; i < 1000; i++)
{
    double left = i / 1000.0;
    double right = (i + 1) / 1000.0;
    Fraction qLeft = LimitDenominator(FromDouble(left), 1000);
    Fraction qRight = LimitDenominator(FromDouble(right), 1000);
    double fLeft = KernelDerivativeT(5, rCritical, qLeft, DerivativeValues(5, qLeft)).ToDouble();
    double fRight = KernelDerivativeT(5, rCritical, qRight, DerivativeValues(5, qRight)).ToDouble();
    if (fLeft == 0 || fLeft * fRight < 0)
    {
        lo = left;
        hi = right;
        bracketFound = true;
        break;
    }
}

if (!bracketFound)
{
    throw new Exception("Aucun encadrement trouvé");
}

for (int i = 0; i < 60; i++)
{
    double middle = (lo + hi) / 2;
    Fraction qLo = LimitDenominator(FromDouble(lo), 1000000000);
    Fraction qMiddle = LimitDenominator(FromDouble(middle), 1000000000);
    double fLo = KernelDerivativeT(5, rCritical, qLo, DerivativeValues(5, qLo)).ToDouble();
    double fMiddle = KernelDerivativeT(5, rCritical, qMiddle, DerivativeValues(5, qMiddle)).ToDouble();
    if (fLo * fMiddle <= 0)
    {
        hi = middle;
    }
    else
    {
        lo = middle;
    }
}

double tRoot = (lo + hi) / 2;
double psiRoot = Math.Acos(tRoot);
Fraction qRoot = LimitDenominator(FromDouble(tRoot), 1000000000);
List<Fraction> recurrenceDerivatives = DerivativeValues(5, qRoot);
List<Fraction> identityDerivatives = DerivativeValuesFromIdentity(5, qRoot);
double residual = KernelDerivativeT(5, rCritical, qRoot, recurrenceDerivatives).ToDouble();
double residualFromIdentity = KernelDerivativeT(5, rCritical, qRoot, identityDerivatives).ToDouble();
if (!(tRoot > -1 && tRoot < 1 && Math.Abs(residual) < 1e-6) || residual != residualFromIdentity)
{
    throw new Exception("Contrôle du point critique échoué");
}

Console.WriteLine($"cos(ψ) ≈ {tRoot.ToString("F10", CultureInfo.InvariantCulture)}; ψ ≈ {psiRoot.ToString("F10", CultureInfo.InvariantCulture)} rad");
Console.WriteLine($"dK_5/dt ≈ {residual.ToString("0.000e+00", CultureInfo.InvariantCulture)}; P'_1(cos ψ) = 1");

Console.WriteLine("Exercice 1 : implémenter verifier_ecart(N), puis tester N=7 et N=20.");
Console.WriteLine("Exercice 2 : comparer exactement le témoin intérieur à l'antipode.");
Console.WriteLine("Exercice 3 : reprendre le temoin de la section 4 avec 0 <= r <= r_7, puis verifier la stricte positivite.");
