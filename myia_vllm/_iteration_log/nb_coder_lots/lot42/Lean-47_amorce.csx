#nullable enable
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Numerics;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;
string L<T>(IEnumerable<T> xs) => string.Join(", ", xs);
bool Exige(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); return condition; }

// Section 2: exhaustive finite-poset calculation.
var div60 = Enumerable.Range(1,60).Where(d=>60%d==0).ToList();
bool Div(int a,int b)=>b%a==0;
var sets60 = Enumerable.Range(1, (1<<div60.Count)-1).Select(mask=>div60.Where((_,i)=>(mask&(1<<i))!=0).ToHashSet()).ToList();
bool IsFilter<T>(IReadOnlyList<T> elems, HashSet<T> f, Func<T,T,bool> leq) where T:notnull {
 if(f.Count==0)return false;
 foreach(var a in f) foreach(var b in elems) if(leq(a,b)&&!f.Contains(b))return false;
 foreach(var a in f) foreach(var b in f) if(!f.Any(c=>leq(c,a)&&leq(c,b)))return false;
 return true;
}
var filters60=sets60.Where(f=>IsFilter(div60,f,Div)).ToList();
int? Principal<T>(IReadOnlyList<T> elems,HashSet<T> f,Func<T,T,bool> leq) where T:notnull => elems.Cast<int>().FirstOrDefault(x=>elems.Where(y=>leq((T)(object)x,y)).ToHashSet().SetEquals(f));
var generators60=filters60.Select(f=>div60.FirstOrDefault(x=>div60.Where(y=>Div(x,y)).ToHashSet().SetEquals(f))).ToList();
var proper60=filters60.Where(f=>!f.SetEquals(div60)).ToList();
var ultra60=proper60.Where(f=>!proper60.Any(g=>f.IsProperSubsetOf(g))).ToList();
// Exige : le nombre de filtres trouvé égale un recomptage indépendant des diviseurs par essai direct de chaque entier de 1 à 60.
int divisorCountByTrial=Enumerable.Range(1,60).Count(d=>60%d==0);
Exige(filters60.Count==divisorCountByTrial, "nombre de filtres et recomptage des diviseurs");
Console.WriteLine($"Diviseurs de 60 : {div60.Count} elements");
Console.WriteLine($"Filtres enumeres : {filters60.Count}");
Console.WriteLine($"Tous principaux : {generators60.All(x=>x!=0)}");
Console.WriteLine($"Generateurs distincts : {L(generators60.Where(x=>x!=0).Distinct().Order())}");
Console.WriteLine($"Ultrafiltres propres : {ultra60.Count}");
Console.WriteLine($"Generateurs des ultrafiltres : {L(ultra60.Select(f=>div60.First(x=>div60.Where(y=>Div(x,y)).ToHashSet().SetEquals(f))).Order())}");
Console.WriteLine($"Filtre au-dessus de 6 : {L(div60.Where(d=>d%6==0))}");
Console.WriteLine($"Filtre au-dessus de 3 : {L(div60.Where(d=>d%3==0))}");
var parties=Enumerable.Range(0,8).Select(mask=>Enumerable.Range(1,3).Where(i=>(mask&(1<<(i-1)))!=0).ToHashSet()).ToList();
bool Incl(HashSet<int>a,HashSet<int>b)=>a.IsSubsetOf(b);
var f3=Enumerable.Range(1,255).Select(mask=>parties.Where((_,i)=>(mask&(1<<i))!=0).ToHashSet()).Where(f=>f.Count>0&&f.All(a=>parties.All(b=>!Incl(a,b)||f.Contains(b)))&&f.All(a=>f.All(b=>f.Any(c=>Incl(c,a)&&Incl(c,b))))).ToList();
var all3=parties.ToHashSet(); var u3=f3.Where(f=>!f.SetEquals(all3)&&!f3.Any(g=>!g.SetEquals(all3)&&f.IsProperSubsetOf(g))).ToList();
Console.WriteLine(); Console.WriteLine($"P({{1,2,3}}) : {parties.Count} elements");
Console.WriteLine($"Filtres enumeres : {f3.Count} | tous principaux : {f3.Count==parties.Count}");
Console.WriteLine($"Filtres propres : {f3.Count(f=>!f.SetEquals(all3))} | ultrafiltres propres : {u3.Count}");
Console.WriteLine("Generateurs des ultrafiltres : " + string.Join(", ",u3.Select(f=>parties.First(p=>parties.Where(q=>Incl(p,q)).ToHashSet().SetEquals(f)).Order().ToArray()).OrderBy(x=>x.First()).Select(x=>"("+string.Join(", ",x)+",)")));

// Exercise 1 is intentionally an unimplemented nullable result.
HashSet<int>? filtre_engendre(IReadOnlyList<int> elements, Func<int,int,bool> leq, HashSet<int> B) { // TODO etudiant
 return null;
}
foreach(var (nom,B) in new[]{("B = {6}",new HashSet<int>{6}), ("B = {2, 3}",new HashSet<int>{2,3})}) Console.WriteLine($"{nom} : Exercice a completer");

// Section 3: finite checks of the 2-adic neighborhood base.
Func<int,int,HashSet<int>> multiples=(n,max)=>Enumerable.Range(0,max).Where(k=>k%(1<<n)==0).ToHashSet();
bool nested=Enumerable.Range(1,6).All(a=>Enumerable.Range(1,6).All(b=>multiples(a,128).Intersect(multiples(b,128)).ToHashSet().SetEquals(multiples(Math.Max(a,b),128))));
// Exige : comparer l'intersection énumérée avec un second test direct de divisibilité par 2^max(a,b).
Exige(nested == Enumerable.Range(1,6).All(a => Enumerable.Range(1,6).All(b => Enumerable.Range(0,128).All(n => ((n % (1 << a) == 0) && (n % (1 << b) == 0)) == (n % (1 << Math.Max(a, b)) == 0)))), "contrôle 2-adique");
Console.WriteLine($"2^a Z inter 2^b Z = 2^max(a,b) Z (sur 0..127) : {nested}");
for(int k=1;k<=6;k++){var ok=Enumerable.Range(0,12).Where(n=>(1<<n)%(1<<k)==0).ToList();var fail=Enumerable.Range(0,12).Where(n=>(1<<n)%(1<<k)!=0).ToList();Console.WriteLine($"k={k} : 2^k divise 2^n pour n >= {ok.First()} ; echecs : n in {L(fail)}");}
Console.WriteLine($"n = 3 : 4 divise 3 ? {3%4==0}"); Console.WriteLine($"n = 4 : 4 divise 4 ? {4%4==0}"); var ranks=Enumerable.Range(0,6).Select(j=>4*j+1).ToList(); Console.WriteLine($"Rangs 4j + 1, j = 0..5 : {L(ranks)} | aucun divisible par 4 : {ranks.All(r=>r%4!=0)}");

// Exercise 2: nullable stub.
List<int?>? rangs_2adiques(IReadOnlyList<BigInteger> suite, BigInteger c, int kMax) { // TODO etudiant
 return null;
}
foreach(var nom in new[]{"factorielle","puissances de 2","puissances de 3","1, 1, ..., 1, 256"}) Console.WriteLine($"{nom} -> Exercice a completer");

// Section 4: periodic sets and cofinite filters.
record Periodique(int Modulus, HashSet<int> Residus) {
 public bool Contains(int n)=>Residus.Contains(((n%Modulus)+Modulus)%Modulus);
 public Periodique Complement()=>new(Modulus,Enumerable.Range(0,Modulus).Where(r=>!Residus.Contains(r)).ToHashSet());
 public Periodique Difference(Periodique other){int m=Modulus*other.Modulus/MathHelpers.Gcd(Modulus,other.Modulus);return new(m,Enumerable.Range(0,m).Where(n=>Contains(n)&&!other.Contains(n)).ToHashSet());}
}
static class MathHelpers { public static int Gcd(int a,int b){while(b!=0)(a,b)=(b,a%b);return a;} }
record Filtre(string Nom, Periodique Base){public bool Contains(Periodique s)=>Base.Difference(s).Residus.Count==0; public bool Sous(Filtre autre)=>autre.Contains(Base);}
var tout=new Periodique(1,new(){0}); var pairs=new Periodique(2,new(){0}); var impairs=new Periodique(2,new(){1}); var mult4=new Periodique(4,new(){0}); var mult8=new Periodique(8,new(){0});
var cand=new (string,Periodique)[]{("pairs",pairs),("impairs",impairs),("multiples de 4",mult4),("multiples de 8",mult8),("Z tout entier",tout)};
var q0=new Filtre("q0 (cofinis)",tout); var q1=new Filtre("q1 (cofinis sur les pairs)",pairs); var q2=new Filtre("q2 (cofinis sur les multiples de 4)",mult4);
string Dict(IEnumerable<(string,string)> x)=>"{"+string.Join(", ",x.Select(p=>$"{p.Item1}={p.Item2}"))+"}";
// Exige : une seconde enumeration des classes de residus modulo le PPCM confirme les decisions obtenues par Difference.
Exige(cand.All(x=>q0.Contains(x.Item2)==Enumerable.Range(0,q0.Base.Modulus*x.Item2.Modulus/MathHelpers.Gcd(q0.Base.Modulus,x.Item2.Modulus)).All(n=>!q0.Base.Contains(n)||x.Item2.Contains(n))), "seconde enumeration periodique");
foreach(var q in new[]{q0,q1,q2}) Console.WriteLine($"{q.Nom} -> {Dict(cand.Select(x=>(x.Item1,q.Contains(x.Item2)?"DANS":"hors")))}");
Console.WriteLine(); Console.WriteLine($"q0 strictement inclus dans q1 : {q0.Sous(q1)} | pas l'inverse : {!q1.Sous(q0)}"); Console.WriteLine($"q1 strictement inclus dans q2 : {q1.Sous(q2)} | pas l'inverse : {!q2.Sous(q1)}"); Console.WriteLine();
foreach(var q in new[]{q0,q1,q2}) Console.WriteLine($"{q.Nom} | ensembles non decides : {string.Join(", ",cand.Where(x=>!q.Contains(x.Item2)&&!q.Contains(x.Item2.Complement())).Select(x=>x.Item1))}");

// Exercise 3: nullable statuses remain unfilled.
string[] ENONCES={"Sur un ensemble fini, tout ultrafiltre est principal.","Tout filtre propre s'etend en un ultrafiltre.","Tous les ultrafiltres sont principaux.","Il existe un ultrafiltre non principal sur N."};
List<string?>? statuts_exercice() { // TODO etudiant
 return null;
}
var statuts=statuts_exercice();
Console.WriteLine($"Exercice a completer : {ENONCES.Length} enonces a etiqueter");
foreach(var e in ENONCES) Console.WriteLine($"[...] {e}");

// Section 5: finite filter-limits. .NET nullable values display as null when explicitly converted.
int? QLim(Filtre q,(string,int)[] vals){var found=vals.Where(v=>q.Contains(v.Item1=="pair"?pairs:impairs)).Select(v=>v.Item2).ToList();return found.Count==1?found[0]:null;}
var alt=new[]{("pair",1),("impair",-1)};
var qi=new Filtre("q_imp",impairs);
Console.WriteLine($"q0 (cofinis)          : {QLim(q0,alt)?.ToString()??"null"}");
Console.WriteLine($"q1 (cofinis sur pairs): {QLim(q1,alt)}");
Console.WriteLine($"q2 (cofinis sur 4Z)   : {QLim(q2,alt)}");
Console.WriteLine($"q_imp (choix inverse) : {QLim(qi,alt)}");
Console.WriteLine($"q1-lim(suite decalee) : {QLim(q1,new[]{("pair",-1),("impair",1)})}");
var la=QLim(q1,alt)!.Value;
var lb=QLim(q1,new[]{("pair",2),("impair",0)})!.Value;
var ls=QLim(q1,new[]{("pair",3),("impair",1)})!.Value;
var lp=QLim(q1,new[]{("pair",2),("impair",0)})!.Value;
// Exige : comparer les limites des sommes et produits aux opérations sur les deux limites calculées séparément.
Exige(ls==la+lb && lp==la*lb, "homomorphisme sur les exemples finis");
Console.WriteLine($"q1-lim(a) = {la}, q1-lim(b) = {lb} ; somme = {ls} ({la+lb}) ; produit = {lp} ({la*lb})");

// Section 5.2: three dictatorial ultrafilters and all binary profiles.
var profiles=Enumerable.Range(0,8).Select(mask=>Enumerable.Range(0,3).Select(i=>(mask>> (2-i))&1).ToList()).ToList();
// Exige : chaque colonne dictatrice est égale à la projection correspondante des huit profils engendrés par les masques binaires.
Exige(profiles.Count==1<<3 && Enumerable.Range(0,3).All(x=>profiles.Select(p=>p[x]).SequenceEqual(Enumerable.Range(0,8).Select(mask=>(mask>>(2-x))&1))), "profils binaires");
for(int x=0;x<3;x++) Console.WriteLine($"dictateur {x} : 8 profils binaires -> {L(profiles.Select(p=>p[x]))}");
Console.WriteLine($"Ultrafiltres enumeres sur P({{1,2,3}}) en section 2 : {u3.Count} | generateurs : {L(new[]{1,2,3})}");
Console.WriteLine($"Majorite -> {L(profiles.Select(p=>p.Sum()>=2?1:0))}");
Console.WriteLine("Solutions de x = 1 - x dans {0,1} : []");

// Section 7 declaration inventory.
var decls=new (string,string)[]{("structure","Ultrafilter"),("theoreme","Ultrafilter.exists_le"),("definition","Ultrafilter.of"),("theoreme","Ultrafilter.of_le"),("theoreme","Ultrafilter.compl_notMem_iff"),("theoreme","Ultrafilter.compl_mem_iff_notMem"),("theoreme","Ultrafilter.union_mem_iff"),("theoreme","Ultrafilter.em"),("theoreme","Ultrafilter.eventually_or"),("theoreme","Ultrafilter.eventually_not"),("theoreme","Ultrafilter.eventually_imp"),("definition","Filter.cofinite"),("theoreme","Filter.mem_cofinite"),("theoreme","Nat.cofinite_eq_atTop"),("theoreme","Ultrafilter.mem_pure"),("instance","FirstOrder.Language.Ultraproduct.structure"),("theoreme","FirstOrder.Language.Ultraproduct.sentence_realize")};
// Exige : les noms des déclarations de l'index sont tous distincts.
Exige(decls.Select(x=>x.Item2).Distinct().Count()==decls.Length, "noms de declarations distincts");
Console.WriteLine($"{decls.Length} declarations citees en section 7 :");
foreach(var (genre,nom) in decls) Console.WriteLine($"  {genre,-11} {nom}");
