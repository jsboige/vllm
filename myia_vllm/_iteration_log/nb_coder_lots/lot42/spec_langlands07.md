[SPEC-DRAFT] LANGLANDS-07-chabauty-kim-iwasawa : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb`

Spec portage C# -- LANGLANDS-07-chabauty-kim-iwasawa — Chabauty–Kim : l'inégalité dimensionnelle par Iwasawa non commutative (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# du carnet « Chabauty–Kim : l'inégalité dimensionnelle par Iwasawa non commutative ». Il calcule la structure des racines C_g, trois routes de la dimension de Weyl, les bornes, Witt/Hilbert, Chebyshev, la parité, le modèle de gain, la cubique de Selmer et une recherche bornée illustrant Faltings. La source utilise `fractions`, `itertools`, `math` ; aucun tirage aléatoire, fichier lu, réseau appelé, figure tracée ni mesure de temps n'apparaît dans les cellules de code lues. L'échelle et les tolérances sont sans objet. Le portage C# doit employer exclusivement la bibliothèque standard .NET.

## Cellules à porter

| Index source | Première ligne verbatim | Archétype | Équivalent .NET attendu |
|---:|---|---|---|
| 3 | `from fractions import Fraction` | types et racines | `Fraction` neuf fondé sur `BigInteger`, `rho`, `racines_positives`, `appariement`; mêmes trois lignes |
| 5 | `def d_lambda_produit(g: int, lam: tuple) -> Fraction:` | démonstration | produit exact de Weyl et neuf dimensions |
| 7 | `def d_lambda_ferme(g: int, lam: tuple) -> Fraction:` | seconde route | factorisation par familles, lot de poids et tableau |
| 9 | `def determinant(matrice: list) -> Fraction:` | troisième route exhaustive | élimination exacte, groupe de Weyl signé, trois routes et tableaux Sp₄/Sp₆ |
| 11 | `def dim_sp(g: int) -> int:` | bornes | dimension, norme, bornes et tableau ; booléens par `ToString()`, formats numériques source conservés |
| 13 | `def mu_mobius(n: int) -> int:` | calcul de séries | Möbius, diviseurs, nombres de Witt, série de Hilbert et contrôles croisés |
| 15 | `def chebyshev_coefs(d: int) -> list:` | polynômes et vérification numérique | récurrence, polynômes, identité trigonométrique et forme close |
| 17 | `print("Le mecanisme du 1/2 : la trace de la conjugaison complexe")` | parité et listes | traces, nombres de Witt impairs et moitiés |
| 19 | `from math import log10` | modèle asymptotique | rapports normalisés, sommes et logarithmes |
| 21 | `print("Le cas n = 1 : la partie abelienne")` | comptage | rangs illustratifs, points projectifs et singularités de la cubique |
| 25 | `# --- Activité : finitude (propriété) vs détermination effective (éléments) ---` | outils de recherche | carré rationnel et recherche bornée ; `BigInteger` pour produits pouvant dépasser `long.MaxValue` |
| 26 | `# --- COTE Finitude : une PROPRIETE, pas une liste ---` | démonstration | assertion et points effectivement trouvés |
| 29 | `def somme_witt(g: int, N: int) -> int:` | exercice | stub C# compilable, `// TODO etudiant`, résultat `null` |
| 30 | `def table_bornes(g: int, poids: list) -> list:` | exercice | stub compilable, `null` |
| 31 | `def points_selmer(p: int) -> int:` | exercice | stub compilable, `null` |
| 32 | `def trace_parite(n: int) -> list:` | exercice | stub compilable, `null` |

Reprendre les cellules markdown aux mêmes indices et types, sans ajouter ni retirer de cellule. Cellule 1 : ajouter ` | [jumeau C#](LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb)` après le lien Rust. Cellule 33 du jumeau C# reprend la barre de navigation Rust mesurée et sa ligne « Python — source du portage » ; Rust reste hors périmètre. README : ajouter ` · [jumeau C#](LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb)` après le lien Rust de la ligne 19.

## Amorce du spécifieur

L’amorce a été exécutée avec `dotnet-script`; la capture est `LANGLANDS-07_amorce.out`. Le type `Fraction` utilise `BigInteger`, réduit par PGCD à la construction, et place le signe au numérateur. Les fonctions et impressions ci-dessous sont celles de l’amorce exécutée, rangées par marqueur de cellule.

### Cellule 3

```csharp
#nullable enable
using System;

using System.Collections.Generic;

using System.Globalization;

using System.Linq;

using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;

CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

readonly struct Fraction : IEquatable<Fraction>, IComparable<Fraction>
{

    public BigInteger N {
 get;

 }

    public BigInteger D {
 get;

 }

    public Fraction(BigInteger n, BigInteger d)
    {

        if (d.IsZero) throw new DivideByZeroException();

        if (d.Sign < 0) {
 n = -n;

 d = -d;

 }

        var gcd = BigInteger.GreatestCommonDivisor(BigInteger.Abs(n), d);

        N = n / gcd;

 D = d / gcd;

    }

    public static implicit operator Fraction(int n) => new(n, 1);

    public static Fraction operator +(Fraction a, Fraction b) => new(a.N*b.D+b.N*a.D,a.D*b.D);

    public static Fraction operator -(Fraction a, Fraction b) => new(a.N*b.D-b.N*a.D,a.D*b.D);

    public static Fraction operator *(Fraction a, Fraction b) => new(a.N*b.N,a.D*b.D);

    public static Fraction operator /(Fraction a, Fraction b) => new(a.N*b.D,a.D*b.N);

    public static Fraction operator -(Fraction a) => new(-a.N,a.D);

    public bool Equals(Fraction b) => N == b.N && D == b.D;

    public override bool Equals(object? obj) => obj is Fraction f && Equals(f);

    public override int GetHashCode() => HashCode.Combine(N,D);

    public int CompareTo(Fraction b) => (N*b.D).CompareTo(b.N*D);

    public override string ToString() => D.IsOne ? N.ToString(CultureInfo.InvariantCulture) : $"{N}/{D}";

    public static Fraction FromDouble(double value)
    {

        long bits = BitConverter.DoubleToInt64Bits(value);

        bool negative = bits < 0;

        int exp = (int)((bits >> 52) & 0x7ff);

        BigInteger mantissa = bits & 0x000fffffffffffffL;

        if (exp != 0) mantissa += BigInteger.One << 52;

        int power = (exp == 0 ? -1074 : exp - 1075);

        BigInteger n = power >= 0 ? mantissa << power : mantissa;

        BigInteger d = power >= 0 ? BigInteger.One : BigInteger.One << -power;

        return new Fraction(negative ? -n : n, d);

    }

    public double ToDouble()
    {

        // Exact rational-to-binary64, nearest/ties-to-even, using BigInteger quotient/remainder.
        if (N.IsZero) return 0.0;

        bool neg = N.Sign < 0;

 BigInteger a = BigInteger.Abs(N), b = D;

        int e = (int)(a.GetBitLength() - b.GetBitLength());

        if (e >= 0 ? a < (b << e) : (a << -e) < b) e--;

        int shift = 52 - e;

        BigInteger num = shift >= 0 ? a << shift : a;

        BigInteger den = shift >= 0 ? b : b << -shift;

        BigInteger q = BigInteger.DivRem(num, den, out BigInteger rem);

        int cmp = (rem << 1).CompareTo(den);

        if (cmp > 0 || (cmp == 0 && !q.IsEven)) q++;

        double v = Math.ScaleB((double)q, -shift);

        return neg ? -v : v;

    }

}

// --- cellule 3 ---
static string Tup(IEnumerable<int> xs) => "(" + string.Join(", ", xs.Select(x => x.ToString(CultureInfo.InvariantCulture))) + (xs.Count()==1 ? "," : "") + ")";

static int[] Rho(int g) => Enumerable.Range(0,g).Select(i=>g-i).ToArray();

static List<int[]> Roots(int g)
{

    var r = new List<int[]>();

    for(int i=0;i<g;i++){
var a=new int[g];

a[i]=2;

r.Add(a);

}

    for(int i=0;i<g;i++) for(int j=i+1;j<g;j++){
var a=new int[g];

a[i]=1;

a[j]=-1;

r.Add(a);

var b=new int[g];

b[i]=1;

b[j]=1;

r.Add(b);

}

    return r;

}

static int Pair(int[] a,int[] b)=>a.Zip(b,(x,y)=>x*y).Sum();

static Fraction WeylProduct(int g,int[] lam)
{

    var rho=Rho(g);

 Fraction t=1;

    foreach(var alpha in Roots(g)) t *= new Fraction(Pair(lam,alpha)+Pair(rho,alpha),Pair(rho,alpha));

    return t;

}

Console.WriteLine("rho(3) = " + Tup(Rho(3)));

Console.WriteLine("nombre de racines positives pour g = 1, 2, 3 : [" + string.Join(", ",new[]{
1,2,3}
.Select(g=>Roots(g).Count)) + "]");

Console.WriteLine("Phi+(C_2) = [" + string.Join(", ",Roots(2).Select(a=>Tup(a))) + "]");

// Exige : le balayage direct des racines donne g + 2*C(g,2) = g^2 pour chaque g testé.
if(new[]{
1,2,3}
.Any(g=>Roots(g).Count!=g*g))throw new InvalidOperationException("comptage des racines");

```

### Cellule 5

```csharp
// --- cellule 5 ---
var exemples = new (int g,int[] lam)[]{
(1,new[]{
0}
),(1,new[]{
1}
),(1,new[]{
5}
),(2,new[]{
0,0}
),(2,new[]{
1,0}
),(2,new[]{
1,1}
),(2,new[]{
2,2}
),(3,new[]{
1,0,0}
),(3,new[]{
1,1,1}
)}
;

foreach(var (g,lam) in exemples) Console.WriteLine($"g={g}  lambda={Tup(lam)}  d_lambda={WeylProduct(g,lam)}");

// Exige : comparer le produit sur les racines à sa factorisation par familles.
if(exemples.Any(x=>!WeylProduct(x.g,x.lam).Equals(WeylClosed(x.g,x.lam))))throw new InvalidOperationException("routes de Weyl");

```

### Cellule 7

```csharp
// --- cellule 7 ---
static Fraction WeylClosed(int g,int[] lam)
{

    var r=Rho(g);

    Fraction a=1,b=1,c=1;

    for(int i=0;i<g;i++)
    {

        a*=new Fraction(r[i]+lam[i],r[i]);

        for(int j=i+1;j<g;j++)
        {

            b*=new Fraction(r[i]-r[j]+lam[i]-lam[j],r[i]-r[j]);

            c*=new Fraction(r[i]+r[j]+lam[i]+lam[j],r[i]+r[j]);

        }

    }

    return a*b*c;

}

var weights=new List<(int,int[])>();

foreach(int g in new[]{
1,2,3}
)
{

    for(int n=0;n<4;n++)
    {

        var a=new int[g];

        a[0]=n;

        weights.Add((g,a));

    }

    for(int n=0;n<3;n++) weights.Add((g,Enumerable.Repeat(n,g).ToArray()));

    if(g>=2)
    {

        foreach(int n in new[]{
0,1,2}
)
        foreach(int m in new[]{
0,1}
)
        {

            var a=new int[g];

            a[0]=n;

            a[1]=m;

            weights.Add((g,a));

        }

    }

}

// Exige : comparer, poids par poids, la route produit à la route factorisée.
var mismatches=weights.Count(x=>!WeylProduct(x.Item1,x.Item2).Equals(WeylClosed(x.Item1,x.Item2)));

if (mismatches != 0) throw new InvalidOperationException("les deux routes de Weyl divergent");

Console.WriteLine($"{weights.Count} poids dominants compares, ecarts entre les deux routes : {mismatches}");

Console.WriteLine("tableau (route 2, formule close) :");

foreach(int g in new[]{
1,2,3}
)
{

    var vals=Enumerable.Range(0,4).Select(n=>
    {

        var a=new int[g];
        a[0]=n;
        return $"{Tup(a)} -> {WeylClosed(g,a)}";
    }
);

    Console.WriteLine($"  g={g} : {string.Join(", ",vals)}");

}

```

### Cellule 9

```csharp
// --- cellule 9 ---
static Fraction Determinant(Fraction[,] matrix)
{

    int n=matrix.GetLength(0);

 var m=(Fraction[,])matrix.Clone();

 Fraction det=1;

    for(int col=0;col<n;col++)
    {

        int pivot=col;

 while(pivot<n && m[pivot,col].Equals((Fraction)0)) pivot++;

        if(pivot==n) return 0;

        if(pivot!=col){
for(int k=0;k<n;k++)(m[col,k],m[pivot,k])=(m[pivot,k],m[col,k]);

det=-det;

}

        det*=m[col,col];

        for(int row=col+1;row<n;row++) if(!m[row,col].Equals((Fraction)0))
        {
var factor=m[row,col]/m[col,col];

for(int k=col;k<n;k++)m[row,k]-=factor*m[col,k];

}

    }

    return det;

}

static IEnumerable<int[]> Permutations(int[] values)
{

    if(values.Length==0){
yield return Array.Empty<int>();

yield break;

}

    for(int i=0;i<values.Length;i++){
var rest=values.Where((_,j)=>j!=i).ToArray();

foreach(var tail in Permutations(rest))yield return new[]{
values[i]}
.Concat(tail).ToArray();

}

}

static IEnumerable<(int[] perm,int[] signs)> WeylGroup(int g)
{

    foreach(var p in Permutations(Enumerable.Range(0,g).ToArray()))
      for(int mask=0;mask<(1<<g);mask++) yield return (p,Enumerable.Range(0,g).Select(j=>(mask&(1<<(g-1-j)))==0?1:-1).ToArray());

}

static int[] ImageRoot(int[] alpha,int[] p,int[] signs){
var image=new int[alpha.Length];

for(int k=0;k<alpha.Length;k++)image[p[k]]+=alpha[k]*signs[k];

return image;

}

static Fraction WeylAlternant(int g,int[] lam)
{

    var r=Rho(g);

    var lr=Enumerable.Range(0,g).Select(i=>lam[i]+r[i]).ToArray();

    Fraction total=0;

    var group=WeylGroup(g).ToList();

    foreach(var (p,s) in group)
    {

        var matrix=new Fraction[g,g];

        for(int i=0;i<g;i++)
        for(int j=0;j<g;j++) matrix[i,j]=0;

        for(int k=0;k<g;k++) matrix[p[k],k]=s[k];

        Fraction prod=1;

        foreach(var alpha in Roots(g)) prod*=new Fraction(Pair(lr,ImageRoot(alpha,p,s)),Pair(r,alpha));

        total+=Determinant(matrix)*prod;

    }

    return total/new Fraction(group.Count,1);

}

// Exige : produit, factorisation et alternance de Weyl coïncident sur chaque poids.
var threeRouteMismatches=weights.Count(x=>!WeylProduct(x.Item1,x.Item2).Equals(WeylClosed(x.Item1,x.Item2))||!WeylProduct(x.Item1,x.Item2).Equals(WeylAlternant(x.Item1,x.Item2)));

if (threeRouteMismatches != 0) throw new InvalidOperationException("les trois routes de Weyl divergent");

Console.WriteLine($"{weights.Count} poids dominants, trois routes independantes, ecarts : {threeRouteMismatches}");

Console.WriteLine("Sp_4 (g=2) : ["+string.Join(", ",new[]{
new[]{
0,0}
,new[]{
1,0}
,new[]{
1,1}
,new[]{
2,0}
,new[]{
2,1}
,new[]{
2,2}
}
.Select(l=>$"({Tup(l)}, {WeylAlternant(2,l)})"))+"]");

Console.WriteLine("Sp_6 (g=3) : ["+string.Join(", ",new[]{
new[]{
0,0,0}
,new[]{
1,0,0}
,new[]{
1,1,0}
,new[]{
1,1,1}
}
.Select(l=>$"({Tup(l)}, {WeylAlternant(3,l)})"))+"]");

```

### Cellule 11

```csharp
// --- cellule 11 ---
static int DimSp(int g)=>2*g*g+g;

static double NormLambda(int[] lam)=>Math.Sqrt(lam.Sum(x=>x*x));

static (Fraction d,double trivial,double nontrivial,double bound,bool criterion) Bounds(int g,int[] lam)
{

    var d=WeylProduct(g,lam);

double df=d.ToDouble(), norm=NormLambda(lam);

int exponent=DimSp(g)-g-1;

    double nt=Math.Pow(1+norm,exponent)/df;

double threshold=Math.Pow(1+norm,exponent/2.0);

    return(d,df,nt,Math.Min(df,nt),df>threshold);

}

static string G4(double x){
string s=x.ToString("G4",CultureInfo.InvariantCulture).Replace("E+","e+").Replace("E-","e-");

return System.Text.RegularExpressions.Regex.Replace(s,"[eE]([+-])(\\d)$","e${1}0${2}");

}

// Exige : comparer la dimension calculée à la somme indépendante des racines C_g, g(2g+1).
if(new[]{
1,2,3}
.Any(g=>DimSp(g)!=g*(2*g+1)))throw new InvalidOperationException("dimension Sp");

Console.WriteLine("D = dim Sp_2g : {"+string.Join(", ",new[]{
1,2,3}
.Select(g=>$"{g}: {DimSp(g)}"))+"}");

Console.WriteLine();

Console.WriteLine("g=1 (Sp_2, D=3) -- la borne non triviale l'emporte des lambda != 0");

foreach(var lam in new[]{
new[]{
0}
,new[]{
1}
,new[]{
2}
,new[]{
5}
}
){
var b=Bounds(1,lam);

Console.WriteLine($"   lambda={Tup(lam)}  d={b.d}  borne={G4(b.bound)}  critere Rem. 3.2 = {b.criterion}");

}

Console.WriteLine();

Console.WriteLine("g=2 (Sp_4, D=10) -- table des bornes");

Console.WriteLine($"{"lambda",-14}{"d",12}{"||lambda||",12}{"triviale",12}{"non triviale",16}{"borne",14}  Rem. 3.2");

foreach(var lam in new[]{
new[]{
0,0}
,new[]{
1,0}
,new[]{
1,1}
,new[]{
5,0}
,new[]{
5,5}
,new[]{
20,20}
,new[]{
50,50}
,new[]{
100,100}
,new[]{
200,100}
,new[]{
600,300}
,new[]{
2000,1000}
}
){
var b=Bounds(2,lam);

Console.WriteLine($"{Tup(lam),-14}{b.d.ToString(),12}{NormLambda(lam),12:F4}{G4(b.trivial),12}{G4(b.nontrivial),16}{G4(b.bound),14}  {(b.criterion?"oui":"non")}");

}

```

### Cellule 13

```csharp
// --- cellule 13 ---
static int Mobius(int n){
if(n<1)throw new ArgumentOutOfRangeException();

int rem=n,sign=1,p=2;

while(p*p<=rem){
if(rem%p==0){
rem/=p;

sign=-sign;

if(rem%p==0)return 0;

}
p+=p==2?1:2;

}
if(rem>1)sign=-sign;

return sign;

}

static int[] Divisors(int n)=>Enumerable.Range(1,n).Where(d=>n%d==0).ToArray();

static BigInteger Witt(int m,int n){
BigInteger total=0;

foreach(int d in Divisors(n))total+=Mobius(d)*BigInteger.Pow(m,n/d);

return total/n;

}

static Fraction[] Hilbert(int m,int max)
{

    var h=Enumerable.Repeat((Fraction)0,max+1).ToArray();

    for(int d=1;d<=max;d++){
int mu=Mobius(d);

if(mu==0)continue;

var coeff=Enumerable.Repeat((Fraction)0,max+1).ToArray();

coeff[0]=1;

coeff[d]=-m;

var b=Enumerable.Repeat((Fraction)0,max+1).ToArray();

for(int k=1;k<=max;k++){
Fraction s=k*coeff[k];

for(int i=1;i<k;i++)s-=i*b[i]*coeff[k-i];

b[k]=s/new Fraction(k,1);

}
for(int k=1;k<=max;k++)h[k]-=new Fraction(mu,d)*b[k];

}

    return h;

}

// Exige : la récurrence logarithmique et la formule de Witt donnent les mêmes coefficients.
Console.WriteLine("mu : {"+string.Join(", ",new[]{
1,2,3,4,6,12,30,36}
.Select(n=>$"{n}: {Mobius(n)}"))+"}");

Console.WriteLine();

foreach(int m in new[]{
2,4,6}
)
{

    var h=Hilbert(m,8);

    var w=Enumerable.Range(1,8).Select(n=>Witt(m,n)).ToArray();

    bool same=Enumerable.Range(1,8).All(n=>h[n].Equals(new Fraction(w[n-1],1)));

    if (!same) throw new InvalidOperationException("Hilbert et Witt divergent");

    Console.WriteLine($"m={m} : Hilbert (forme logarithmique) = [{string.Join(", ",Enumerable.Range(1,4).Select(n=>$"'{h[n]}'"))}]");

    Console.WriteLine($"      Witt (forme close)                = [{string.Join(", ",w.Take(4))}]   identique : {same}");

}

Console.WriteLine();

Console.WriteLine("coefficient quadratique (m^2 - m)/2 -- la moitie qui structure la suite :");

foreach(int m in new[]{
2,4,6}
){
var h=Hilbert(m,4);

var half=new Fraction(m*m-m,2);

Console.WriteLine($"   m={m} : coefficient t^2 = {h[2]}   (m^2 - m)/2 = {half}");

}

```

### Cellule 15

```csharp
// --- cellule 15 ---
static int[] ChebCoeffs(int d){
if(d==0)return new[]{
2}
;

if(d==1)return new[]{
0,1}
;

int[] p0={
2}
,p1={
0,1}
;

for(int k=2;k<=d;k++){
var next=new int[p1.Length+1];

for(int i=0;i<p1.Length;i++)next[i+1]+=p1[i];

for(int i=0;i<p0.Length;i++)next[i]-=p0[i];

p0=p1;

p1=next;

}
return p1;

}

static double Cheb(int d,double x){
var c=ChebCoeffs(d);

Fraction exact=0;

Fraction fx=Fraction.FromDouble(x);

Fraction power=1;

for(int i=0;i<c.Length;i++){
exact+=c[i]*power;

power*=fx;

}
return exact.ToDouble();

}

static string Polynomial(int[] c){
var terms=new List<string>();

for(int i=0;i<c.Length;i++){
int v=c[i];

if(v==0)continue;

string term=i==0?Math.Abs(v).ToString(CultureInfo.InvariantCulture):i==1?(Math.Abs(v)==1?"x":$"{Math.Abs(v)}x"):(Math.Abs(v)==1?$"x^{i}":$"{Math.Abs(v)}x^{i}");

terms.Add((v<0?"-":terms.Count>0?"+":"")+term);

}
return terms.Count==0?"0":string.Join(" ",terms);

}

// Exige : comparer l'évaluation exacte par Fraction à l'expression fermée de Chebyshev.
static Fraction ChebExact(int d,Fraction x){
var coefs=ChebCoeffs(d);

Fraction total=0;

Fraction power=1;

for(int i=0;i<coefs.Length;i++){
total+=coefs[i]*power;

power*=x;

}
return total;

}

foreach(Fraction x in new[]{
new Fraction(5,2),new Fraction(3,1),new Fraction(7,2)}
)
for(int d=1;d<=6;d++)
{

    Fraction identity=ChebExact(d,x)*ChebExact(d,x)-ChebExact(d-1,x)*ChebExact(d+1,x);

    if(!identity.Equals(4-x*x))throw new InvalidOperationException("identité de Chebyshev exacte");

}

Console.WriteLine("premiers polynomes de Chebyshev rescale :");

for(int d=1;d<=5;d++)Console.WriteLine($"   P_{d}(x) = {Polynomial(ChebCoeffs(d))}");

Console.WriteLine();

Console.WriteLine("identite P_d(2 cos theta) = 2 cos(d theta) :");

foreach(double theta in new[]{
0.3,1.1,2.0}
){
double max=0;

foreach(int d in new[]{
1,2,3,5,8}
)max=Math.Max(max,Math.Abs(Cheb(d,2*Math.Cos(theta))-2*Math.Cos(d*theta)));

Console.WriteLine($"   theta = {theta.ToString("0.0",CultureInfo.InvariantCulture)} : ecart maximal = {max.ToString("0.000e+00",CultureInfo.InvariantCulture)}");

}

Console.WriteLine();

Console.WriteLine("forme close ((x +- racine(x^2 - 4))/2)^d + ... :");

foreach(double x in new[]{
2.5,3.0,5.0}
){
double root=Math.Sqrt(x*x-4),closed=Math.Pow((x+root)/2,6)+Math.Pow((x-root)/2,6);

Console.WriteLine($"   x = {x.ToString("0.0",CultureInfo.InvariantCulture)} : recurrence = {Cheb(6,x):F10}   forme close = {closed:F10}");

}

```

### Cellule 17

```csharp
// --- cellule 17 ---
// Exige : la suite calculée satisfait la récurrence de pas deux et chaque Witt impair est pair.
static BigInteger AperiodicWords(int m,int k){
var a=new BigInteger[k+1];

a[1]=m;

for(int n=2;n<=k;n++){
BigInteger sum=0;

foreach(int d in Divisors(n).Where(d=>d<n))sum+=a[d];

a[n]=BigInteger.Pow(m,n)-sum;

}
return a[k];

}

foreach(int m in new[]{
2,4,6}
)for(int k=1;k<=7;k++)if(AperiodicWords(m,k)/k!=Witt(m,k))throw new InvalidOperationException("récurrence des mots apériodiques");

Console.WriteLine("Le mecanisme du 1/2 : la trace de la conjugaison complexe");

Console.WriteLine();

Console.WriteLine("Sur les pieces de degre n de l'algebre enveloppante, la source etablit la recurrence");

Console.WriteLine("   tr(sigma | A_n) = tr(sigma | A_{n-2}),   avec   tr(sigma | A_0) = 1   et   tr(sigma | V) = 0");

Console.WriteLine("d'ou une suite de traces nulle sur les degres impairs :");

var traces=Enumerable.Range(0,8).Select(n=>n%2==0?1:0).ToArray();

Console.WriteLine("   n        : ["+string.Join(", ",Enumerable.Range(0,8))+"]");

Console.WriteLine("   tr(sigma): ["+string.Join(", ",traces)+"]");

Console.WriteLine();

Console.WriteLine("Consequence (Remark 4.17) : pour k impair, dim L_k^- = (1/2) dim L_k = b_k / 2 ;");

Console.WriteLine("en general (Proposition 4.16), dim L_k^- = b_k/2 + O(alpha^(n/2)/n).");

Console.WriteLine();

Console.WriteLine("Sur le modele de l'algebre de Lie libre (majorant de b_k), la parite se verifie :");

foreach(int g in new[]{
1,2,3}
){
int m=2*g;

var odd=Enumerable.Range(0,6).Select(i=>2*i+1).Select(k=>(k,b:(int)Witt(m,k))).ToArray();

bool even=odd.All(x=>x.b%2==0);

Console.WriteLine($"   g={g} (m={m}) : b_k pour k impair = ["+string.Join(", ",odd.Select(x=>$"({x.k}, {x.b})"))+"]");

Console.WriteLine($"        tous pairs : {even}   ->  b_k / 2 = ["+string.Join(", ",odd.Select(x=>x.b/2))+"]");

}

```

### Cellule 19

```csharp
// --- cellule 19 ---
static double DeltaWitt(int m,int k){
double d=0;

foreach(int q in Divisors(k))if(q>1)d+=Mobius(q)*Math.Pow(m,k/q-k);

return d;

}

static double RatioWitt(int m,int k,int n)=>(double)n/k*Math.Pow(m,k-n)*(1+DeltaWitt(m,k))/(1+DeltaWitt(m,n));

static double LogWitt(int m,int n)=>n*Math.Log10(m)+Math.Log10(1+DeltaWitt(m,n))-Math.Log10(n);

static (double total,double weighted,double logsum) SumBounds(int g,int n){
int m=2*g,D=DimSp(g);

double s=0,w=0;

for(int k=1;k<=n;k++){
double r=RatioWitt(m,k,n);

s+=r;

w+=r*Math.Min(1,Math.Pow(k,-1.0/(D+1)));

}
return(s,w,LogWitt(m,n)+Math.Log10(s));

}

// Exige : comparer les sommes normalisées directes et pondérées, et le logarithme obtenu par delta.
Console.WriteLine("Le gain de puissance du theoreme 1.4 : dim H^2(G, L_k) < A b_k k^{-1/(D+1)}");

Console.WriteLine("Sommee sur k <= n : la borne triviale sert pour les petits k, la borne avec gain pour les grands.");

Console.WriteLine("Modele A = 1 (la constante A de la source n'est pas effective), b_k = nombre de Witt :");

Console.WriteLine("Les sommes sont normalisees par b_n (les valeurs exactes depassent la limite de conversion).");

Console.WriteLine();

foreach(int g in new[]{
2,3}
){
int D=DimSp(g);

Console.WriteLine($"-- g={g} (Sp_{2*g}, D={D})");

foreach(int n in new[]{
100,1000,10000}
){
var (total,weighted,logsum)=SumBounds(g,n);

if(!(weighted>0 && weighted<=total))throw new InvalidOperationException("somme pondérée hors bornes");

Console.WriteLine($"   n={n,6} : somme b_k / b_n = {total:F6}   [log10 de la somme exacte = {logsum:F1}]");

Console.WriteLine($"              moitie de la somme = {total/2:F6}");

Console.WriteLine($"              somme ponderee = {weighted:F6}   rapport a la moitie = {weighted/(total/2):F4}");

}
Console.WriteLine($"   ordre de grandeur du seuil : 2^(D+1) = {BigInteger.One << (D+1)}");

Console.WriteLine();

}

```

### Cellule 21

```csharp
// --- cellule 21 ---
// Exige : le compte affine est ramené au compte projectif par les orbites de taille p-1.
Console.WriteLine("Le cas n = 1 : la partie abelienne");

foreach(int g in new[]{
1,2,3}
){
int b1=(int)Witt(2*g,1);

Console.WriteLine($"   genre g={g} : dim V = dim H^1_et(J) = 2g = {2*g} ; dim(U_1^dR / F^0) ≫ b_1 - g = {b1} - {g}");

Console.WriteLine($"        condition du diagramme de Kim : r < {b1-g} ; condition de Chabauty classique : r < g = {g}");

}
Console.WriteLine();

static int CountSelmer(int p,bool singular){
int affine=0;

for(int x=0;x<p;x++)for(int y=0;y<p;y++)for(int z=0;z<p;z++){
if((3*x*x*x+4*y*y*y+5*z*z*z)%p!=0)continue;

if(!singular||((9*x*x)%p==0&&(12*y*y)%p==0&&(15*z*z)%p==0))affine++;

}
return (affine-1)/(p-1);

}

static int CountTwoLayers(int p){
int zOne=0,zZero=0;

for(int x=0;x<p;x++)for(int y=0;y<p;y++){
if((3*x*x*x+4*y*y*y+5)%p==0)zOne++;

if((3*x*x*x+4*y*y*y)%p==0)zZero++;

}
return zOne+(zZero-1)/(p-1);

}

foreach(int p in new[]{
5,7,11,13,17,19}
)if(CountTwoLayers(p)!=CountSelmer(p,false))throw new InvalidOperationException("comptage par deux nappes");

Console.WriteLine("La cubique de Selmer 3x^3 + 4y^3 + 5z^3 = 0 (genre 1) :");

foreach(int p in new[]{
5,7,11,13,17,19}
)Console.WriteLine($"   p={p} : #C(F_p) = {CountSelmer(p,false),4}   points singuliers = {CountSelmer(p,true)}");

Console.WriteLine();

Console.WriteLine("Rang cite : le jacobien de la cubique de Selmer est de rang 0 sur Q (fait classique, cite).");

Console.WriteLine("La cubique n'a aucun point rationnel (Selmer 1951) malgre des points partout localement :");

Console.WriteLine("c'est le contre-exemple fondateur du principe local-global. La condition de Chabauty");

Console.WriteLine("est donc satisfaite des le niveau n = 1.");

```

### Cellule 25

```csharp
// --- cellule 25 ---
static BigInteger ISqrt(BigInteger n){
if(n<0)throw new ArgumentOutOfRangeException();

if(n<2)return n;

BigInteger x=n,y=(x+1)>>1;

while(y<x){
x=y;

y=(x+n/x)>>1;

}
return x;

}

static Fraction? RationalSquareRoot(Fraction r){
if(r.N<0)return null;

var a=ISqrt(r.N);

var b=ISqrt(r.D);

return a*a==r.N&&b*b==r.D?new Fraction(a,b):null;

}

static List<(Fraction x,Fraction y)> RationalPoints(int bound){
var found=new List<(Fraction,Fraction)>();

for(int xa=-bound;xa<=bound;xa++)for(int xb=1;xb<=bound;xb++){
if(BigInteger.GreatestCommonDivisor(Math.Abs(xa),xb)!=1)continue;

var x=new Fraction(xa,xb);

var f=x*x*x*x*x+1;

var y=RationalSquareRoot(f);

if(y.HasValue){
found.Add((x,y.Value));

if(!y.Value.Equals((Fraction)0))found.Add((x,-y.Value));

}
}
return found.OrderBy(t=>t.Item1).ThenBy(t=>t.Item2).ToList();

}

```

### Cellule 26

```csharp
// --- cellule 26 ---
// Exige : l'énumération donne des points uniques; la borne est pédagogique, pas une preuve d'exhaustivité.
string finitude="C(Q) est FINI";

Console.WriteLine("COTE FINITUDE (Faltings)  : "+finitude);

Console.WriteLine("  -> 0 point nommé. L'assertion porte sur la taille, pas sur les éléments.\n");

var foundPoints=RationalPoints(10);

if(foundPoints.Distinct().Count()!=foundPoints.Count || foundPoints.Any(t=>!(t.Item2*t.Item2).Equals(t.Item1*t.Item1*t.Item1*t.Item1*t.Item1+1)))throw new InvalidOperationException("point rationnel invalide ou dupliqué");

Console.WriteLine("COTE DETERMINATION EFFECTIVE (recherche bornée, B=10) :");

foreach(var (x,y) in foundPoints)Console.WriteLine($"    (x, y) = ({x}, {y})");

Console.WriteLine($"\n  -> {foundPoints.Count} points CONCRETS (affine) ; + 1 point à l'infini.");

Console.WriteLine("  La recherche *produit* la liste : c'est le contenu que la finitude n'a pas.");

```

### Cellule 29

```csharp
// --- cellule 29 ---
static BigInteger? somme_witt(int g,int n){
 // TODO etudiant
    // TODO etudiant
    return null;

}

BigInteger? resultat29=somme_witt(2,4);

 // TODO etudiant

```

### Cellule 30

```csharp
// --- cellule 30 ---
static List<(int[] lambda,Fraction d,double borne,bool critere)>? table_bornes(int g,List<int[]> poids){
 // TODO etudiant
    // TODO etudiant
    return null;

}

List<(int[] lambda,Fraction d,double borne,bool critere)>? resultat30=table_bornes(2,new List<int[]>{
new[]{
2,2}
}
);

 // TODO etudiant

```

### Cellule 31

```csharp
// --- cellule 31 ---
static int? points_selmer(int p){
 // TODO etudiant
    // TODO etudiant
    return null;

}

int? resultat31=points_selmer(7);

 // TODO etudiant

```

### Cellule 32

```csharp
// --- cellule 32 ---
static List<int>? trace_parite(int n){
 // TODO etudiant
    // TODO etudiant
    return null;

}

List<int>? resultat32=trace_parite(5);

 // TODO etudiant
```

### Sortie observée

```text
rho(3) = (3, 2, 1)
nombre de racines positives pour g = 1, 2, 3 : [1, 4, 9]
Phi+(C_2) = [(2, 0), (0, 2), (1, -1), (1, 1)]
g=1  lambda=(0,)  d_lambda=1
g=1  lambda=(1,)  d_lambda=2
g=1  lambda=(5,)  d_lambda=6
g=2  lambda=(0, 0)  d_lambda=1
g=2  lambda=(1, 0)  d_lambda=4
g=2  lambda=(1, 1)  d_lambda=5
g=2  lambda=(2, 2)  d_lambda=14
g=3  lambda=(1, 0, 0)  d_lambda=6
g=3  lambda=(1, 1, 1)  d_lambda=14
33 poids dominants compares, ecarts entre les deux routes : 0
tableau (route 2, formule close) :
  g=1 : (0,) -> 1, (1,) -> 2, (2,) -> 3, (3,) -> 4
  g=2 : (0, 0) -> 1, (1, 0) -> 4, (2, 0) -> 10, (3, 0) -> 20
  g=3 : (0, 0, 0) -> 1, (1, 0, 0) -> 6, (2, 0, 0) -> 21, (3, 0, 0) -> 56
33 poids dominants, trois routes independantes, ecarts : 0
Sp_4 (g=2) : [((0, 0), 1), ((1, 0), 4), ((1, 1), 5), ((2, 0), 10), ((2, 1), 16), ((2, 2), 14)]
Sp_6 (g=3) : [((0, 0, 0), 1), ((1, 0, 0), 6), ((1, 1, 0), 14), ((1, 1, 1), 14)]
D = dim Sp_2g : {1: 3, 2: 10, 3: 21}

g=1 (Sp_2, D=3) -- la borne non triviale l'emporte des lambda != 0
   lambda=(0,)  d=1  borne=1  critere Rem. 3.2 = False
   lambda=(1,)  d=2  borne=1  critere Rem. 3.2 = True
   lambda=(2,)  d=3  borne=1  critere Rem. 3.2 = True
   lambda=(5,)  d=6  borne=1  critere Rem. 3.2 = True

g=2 (Sp_4, D=10) -- table des bornes
lambda                   d  ||lambda||    triviale    non triviale         borne  Rem. 3.2
(0, 0)                   1      0.0000           1               1             1  non
(1, 0)                   4      1.0000           4              32             4  non
(1, 1)                   5      1.4142           5            95.6             5  non
(5, 0)                  56      5.0000          56            4999            56  non
(5, 5)                  91      7.0711          91       2.452e+04            91  non
(20, 20)              3311     28.2843        3311       5.578e+06          3311  non
(50, 50)             45526     70.7107   4.553e+04       2.142e+08     4.553e+04  non
(100, 100)          348551    141.4214   3.486e+05        3.41e+09     3.486e+05  non
(200, 100)       104060401    223.6068   1.041e+08       2.771e+08     1.041e+08  non
(600, 300)      8208541201    670.8204   8.209e+09       7.525e+09     7.525e+09  oui
(2000, 1000)  1004006004001   2236.0680   1.004e+12       2.793e+11     2.793e+11  oui
mu : {1: 1, 2: -1, 3: -1, 4: 0, 6: 1, 12: 0, 30: -1, 36: 0}

m=2 : Hilbert (forme logarithmique) = ['2', '1', '2', '3']
      Witt (forme close)                = [2, 1, 2, 3]   identique : True
m=4 : Hilbert (forme logarithmique) = ['4', '6', '20', '60']
      Witt (forme close)                = [4, 6, 20, 60]   identique : True
m=6 : Hilbert (forme logarithmique) = ['6', '15', '70', '315']
      Witt (forme close)                = [6, 15, 70, 315]   identique : True

coefficient quadratique (m^2 - m)/2 -- la moitie qui structure la suite :
   m=2 : coefficient t^2 = 1   (m^2 - m)/2 = 1
   m=4 : coefficient t^2 = 6   (m^2 - m)/2 = 6
   m=6 : coefficient t^2 = 15   (m^2 - m)/2 = 15
premiers polynomes de Chebyshev rescale :
   P_1(x) = x
   P_2(x) = -2 +x^2
   P_3(x) = -3x +x^3
   P_4(x) = 2 -4x^2 +x^4
   P_5(x) = 5x -5x^3 +x^5

identite P_d(2 cos theta) = 2 cos(d theta) :
   theta = 0.3 : ecart maximal = 1.554e-15
   theta = 1.1 : ecart maximal = 6.661e-16
   theta = 2.0 : ecart maximal = 2.220e-16

forme close ((x +- racine(x^2 - 4))/2)^d + ... :
   x = 2.5 : recurrence = 64.0156250000   forme close = 64.0156250000
   x = 3.0 : recurrence = 322.0000000000   forme close = 322.0000000000
   x = 5.0 : recurrence = 12098.0000000000   forme close = 12098.0000000000
Le mecanisme du 1/2 : la trace de la conjugaison complexe

Sur les pieces de degre n de l'algebre enveloppante, la source etablit la recurrence
   tr(sigma | A_n) = tr(sigma | A_{n-2}),   avec   tr(sigma | A_0) = 1   et   tr(sigma | V) = 0
d'ou une suite de traces nulle sur les degres impairs :
   n        : [0, 1, 2, 3, 4, 5, 6, 7]
   tr(sigma): [1, 0, 1, 0, 1, 0, 1, 0]

Consequence (Remark 4.17) : pour k impair, dim L_k^- = (1/2) dim L_k = b_k / 2 ;
en general (Proposition 4.16), dim L_k^- = b_k/2 + O(alpha^(n/2)/n).

Sur le modele de l'algebre de Lie libre (majorant de b_k), la parite se verifie :
   g=1 (m=2) : b_k pour k impair = [(1, 2), (3, 2), (5, 6), (7, 18), (9, 56), (11, 186)]
        tous pairs : True   ->  b_k / 2 = [1, 1, 3, 9, 28, 93]
   g=2 (m=4) : b_k pour k impair = [(1, 4), (3, 20), (5, 204), (7, 2340), (9, 29120), (11, 381300)]
        tous pairs : True   ->  b_k / 2 = [2, 10, 102, 1170, 14560, 190650]
   g=3 (m=6) : b_k pour k impair = [(1, 6), (3, 70), (5, 1554), (7, 39990), (9, 1119720), (11, 32981550)]
        tous pairs : True   ->  b_k / 2 = [3, 35, 777, 19995, 559860, 16490775]
Le gain de puissance du theoreme 1.4 : dim H^2(G, L_k) < A b_k k^{-1/(D+1)}
Sommee sur k <= n : la borne triviale sert pour les petits k, la borne avec gain pour les grands.
Modele A = 1 (la constante A de la source n'est pas effective), b_k = nombre de Witt :
Les sommes sont normalisees par b_n (les valeurs exactes depassent la limite de conversion).

-- g=2 (Sp_4, D=10)
   n=   100 : somme b_k / b_n = 1.337854   [log10 de la somme exacte = 58.3]
              moitie de la somme = 0.668927
              somme ponderee = 0.880491   rapport a la moitie = 1.3163
   n=  1000 : somme b_k / b_n = 1.333779   [log10 de la somme exacte = 599.2]
              moitie de la somme = 0.666889
              somme ponderee = 0.711819   rapport a la moitie = 1.0674
   n= 10000 : somme b_k / b_n = 1.333378   [log10 de la somme exacte = 6016.7]
              moitie de la somme = 0.666689
              somme ponderee = 0.577189   rapport a la moitie = 0.8658
   ordre de grandeur du seuil : 2^(D+1) = 2048

-- g=3 (Sp_6, D=21)
   n=   100 : somme b_k / b_n = 1.202434   [log10 de la somme exacte = 75.9]
              moitie de la somme = 0.601217
              somme ponderee = 0.975422   rapport a la moitie = 1.6224
   n=  1000 : somme b_k / b_n = 1.200240   [log10 de la somme exacte = 775.2]
              moitie de la somme = 0.600120
              somme ponderee = 0.876816   rapport a la moitie = 1.4611
   n= 10000 : somme b_k / b_n = 1.200024   [log10 de la somme exacte = 7777.6]
              moitie de la somme = 0.600012
              somme ponderee = 0.789536   rapport a la moitie = 1.3159
   ordre de grandeur du seuil : 2^(D+1) = 4194304

Le cas n = 1 : la partie abelienne
   genre g=1 : dim V = dim H^1_et(J) = 2g = 2 ; dim(U_1^dR / F^0) ≫ b_1 - g = 2 - 1
        condition du diagramme de Kim : r < 1 ; condition de Chabauty classique : r < g = 1
   genre g=2 : dim V = dim H^1_et(J) = 2g = 4 ; dim(U_1^dR / F^0) ≫ b_1 - g = 4 - 2
        condition du diagramme de Kim : r < 2 ; condition de Chabauty classique : r < g = 2
   genre g=3 : dim V = dim H^1_et(J) = 2g = 6 ; dim(U_1^dR / F^0) ≫ b_1 - g = 6 - 3
        condition du diagramme de Kim : r < 3 ; condition de Chabauty classique : r < g = 3

La cubique de Selmer 3x^3 + 4y^3 + 5z^3 = 0 (genre 1) :
   p=5 : #C(F_p) =    6   points singuliers = 1
   p=7 : #C(F_p) =    3   points singuliers = 0
   p=11 : #C(F_p) =   12   points singuliers = 0
   p=13 : #C(F_p) =    9   points singuliers = 0
   p=17 : #C(F_p) =   18   points singuliers = 0
   p=19 : #C(F_p) =   12   points singuliers = 0

Rang cite : le jacobien de la cubique de Selmer est de rang 0 sur Q (fait classique, cite).
La cubique n'a aucun point rationnel (Selmer 1951) malgre des points partout localement :
c'est le contre-exemple fondateur du principe local-global. La condition de Chabauty
est donc satisfaite des le niveau n = 1.
COTE FINITUDE (Faltings)  : C(Q) est FINI
  -> 0 point nommé. L'assertion porte sur la taille, pas sur les éléments.

COTE DETERMINATION EFFECTIVE (recherche bornée, B=10) :
    (x, y) = (-1, 0)
    (x, y) = (0, -1)
    (x, y) = (0, 1)

  -> 3 points CONCRETS (affine) ; + 1 point à l'infini.
  La recherche *produit* la liste : c'est le contenu que la finitude n'a pas.
```

## Acceptation

- Structure : conserver les mêmes cellules, indices et types que la source ; n’ajouter ni retirer de cellule ; une fonction reste dans la cellule dont le texte l’explique.
- Culture : fixer `CultureInfo.DefaultThreadCurrentCulture` et `CultureInfo.DefaultThreadCurrentUICulture` à `CultureInfo.InvariantCulture` dans la première cellule de code ; passer explicitement `CultureInfo.InvariantCulture` à chaque formatage.
- Démonstrations : calculer toutes les valeurs ; chaque `// Exige :` est suivi d’un contrôle actif qui lève `InvalidOperationException`, jamais `System.Diagnostics.Debug.Assert` ; ne recopier aucune constante d’une sortie Python ; aucun contrôle ne bloque un changement de paramètre. Les contrôles actifs sont dans les cellules 3, 5, 7, 9, 11, 13, 15, 17, 19, 21 et 26.
- Exercices : les cellules 29, 30, 31 et 32 restent compilables, portent `// TODO etudiant` et rendent `null`. Les cellules 30 et 32 annotent une référence avec `?` et commencent donc par `#nullable enable` dans le notebook ; aucune sortie ne porte `CS8632`.
- Formes imprimées (règle du coordinateur du 31/12) : les nombres et verdicts suivent les valeurs de la source, la mise en page des composites est celle de C# ; aucune forme Python n’est reconstruite par une fonction ou une classe utilitaire ; tout exposant scientifique imprimé garde au moins deux chiffres.
- Identifiants : conserver les noms de source valides en C# — `rho`, `racines_positives`, `appariement`, `d_lambda_produit`, `d_lambda_ferme`, `determinant`, `groupe_weyl`, `image_racine`, `d_lambda_weyl`, `dim_sp`, `norme_lambda`, `bornes`, `mu_mobius`, `diviseurs`, `witt_nombre`, `log_serie`, `serie_hilbert_libre`, `chebyshev_coefs`, `chebyshev_rescale`, `polynome_texte`, `compter_points_selmer`, `compter_singuliers`, `carre_parfait_rat`, `points_ordonnees`, `somme_witt`, `table_bornes`, `points_selmer`, `trace_parite` ; réécrire les commentaires sans littéral ni idiome Python.
- Liens mesurés : le carnet Rust ne porte pas de barre de navigation en cellule 0 ; sa ligne de navigation est en cellule 1 : `| [← 06 — Opérateurs de Hecke natif](06-operateurs-de-hecke-natif.ipynb) | [Série Langlands](README.md) | [08 — BSD : le rang et le coefficient directeur →](LANGLANDS-08-bsd-rang-et-coefficient-directeur-Python.ipynb) | | [jumeau Python](LANGLANDS-07-chabauty-kim-iwasawa-Python.ipynb)`. Le jumeau C# reprend cette forme mesurée, en ajoutant ` | [jumeau Rust](LANGLANDS-07-chabauty-kim-iwasawa-Rust.ipynb)` et ` | [jumeau C#](LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb)` selon le rôle de la page ; le Rust reste inchangé. Le README mesuré est `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/README.md`, ligne 19 : `| 07 | [LANGLANDS-07-chabauty-kim-iwasawa-Python.ipynb](LANGLANDS-07-chabauty-kim-iwasawa-Python.ipynb) · [jumeau Rust](LANGLANDS-07-chabauty-kim-iwasawa-Rust.ipynb) | Zehavi (MPI), *The Chabauty–Kim dimension inequality via noncommutative Iwasawa theory* (arXiv 2611.18218v1, **préprint du 13/11/2026, non relu**) — la conjecture de Kim (2009) démontrée pour toute courbe lisse projective de genre $g \ge 2$ sur $\mathbb{Q}$, sans restriction CM ; poids dominants de $Sp_{2g}$, $d_\lambda$ par trois routes indépendantes, table des bornes du th. 1.1, séries de Witt et mécanisme du $\tfrac12$, cas abélien $n = 1$ sur la cubique de Selmer | Lire la preuve d'une inégalité dimensionnelle par Iwasawa non commutative : les poids dominants de $Sp_{2g}$, les trois routes vers $d_\lambda$ et la borne du théorème 1.1 ; **§ hors gel (2026-12-02, #29843)** : confrontation avec la formalisation Lean `AxiomMath/Mordell` du théorème de Faltings (Bombieri–Vojta) — **finitude** de `C(k)`, pas **détermination effective** des points, rendue tangible par une recherche bornée | Python stdlib |`; ajouter ` · [jumeau C#](LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb)` après le lien Rust, sans déplacer ni ajouter de ligne.
- Fiche de paire : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, `engines:` par côté (C# : `bibliothèque standard .NET seule`), `implementation_independence: independent-rewrite`; `known_differences` nomme les formes idiomatiques .NET et l’exposant réécrit. Provenance mesurée : blob `a75f51643e487f43f7f4bc7e60d8198f4a84873b`, introduction `369dd332e5a8ccdbc11d008c3d64f72b13957c36`, arbre `977d58e2143018111ff3a8236091abbd8cb557f0`.
- Mesures conservées : la cellule 15 dépend de `Math.Cos` de la plateforme ; les trois écarts recalculés sont ceux de la source. La recherche bornée produit trois points affines distincts et évite le doublon pour la racine nulle. Pas d’aléa, de fichier lu, de réseau, de mesure du temps ni de figure : échelle et tolérance sans objet.
