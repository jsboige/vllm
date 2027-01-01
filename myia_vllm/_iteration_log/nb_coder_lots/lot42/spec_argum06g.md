[SPEC-DRAFT] Argumentation-06g-Evidences-Residuelles : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles-CSharp.ipynb`

Spec portage C# -- Argumentation-06g-Evidences-Residuelles — Évidences résiduelles : présence, identification et révision sous hypothèses (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# du carnet Argumentation-06g-Evidences-Residuelles : énumérer les couples (latent, bruit) compatibles avec une observation, séparer le verdict de présence du verdict d’identification, exhiber un contre-témoin et étudier l’effet d’un resserrement de la borne de bruit. La source importe `typing` (Callable, Dict, List, Optional, Sequence, Tuple) et `itertools.product` ; ce sont des racines Python, sans dépendance NuGet à ajouter. Elle ne trace aucune figure, ne tire pas au hasard, ne lit aucun fichier, n’appelle pas le réseau et ne mesure pas le temps (inspection cellule par cellule). Le portage utilise uniquement la bibliothèque standard .NET.

La difficulté de forme est l’affichage des collections : la source Python imprime des listes de tuples, alors que le jumeau C# doit laisser les tuples et les booléens prendre leur forme .NET (`(a, b)`, `True`/`False`) et ne doit créer aucun formateur pour imiter Python. Les valeurs et verdicts restent ceux du modèle ; l’habillage numérique des lignes (alignement de 22 caractères) est conservé. Le jumeau Rust confirme le découpage en cellules et la progression pédagogique ; ses aides `fmt_couples`/`fmt_ints` et chaînes de formatage Rust ne sont pas à reproduire comme utilitaires d’imitation Python.

Les 28 cellules et leurs types restent inchangés. La cellule 0 est le titre ; la cellule 1 du Python ajoute en fin de barre ` | [jumeau C#](Argumentation-06g-Evidences-Residuelles-CSharp.ipynb)`. La cellule 0 du C# reprend la barre mesurée sur le Rust, avec `[jumeau Python]` et `[jumeau Rust]`, puis ajoute une ligne `**Python — source du portage** : [Argumentation-06g-Evidences-Residuelles-Python.ipynb](Argumentation-06g-Evidences-Residuelles-Python.ipynb)`. Le Rust est hors périmètre et reste intact. Dans le README du dossier, la ligne 19 ajoute ` · [jumeau C#](Argumentation-06g-Evidences-Residuelles-CSharp.ipynb)` après le lien Rust, dans la même ligne.

Identifiants C# valides conservés : `LIMIT`, `VUE_EXACTE`, `VUE_SIGNE`, `VUE_MAGNITUDE`, `VUES`, `candidats`, `taille_univers`, `ETABLI`, `REFUTE`, `INDETERMINE`, `INCOHERENT`, `IDENTIFIE`, `NON_IDENTIFIE`, `verdict_presence`, `verdict_identification`, `evaluer`, `CAS_SIMPLES`, `oracle_independant`, `nb_cas`, `nb_accords`, `verdict_presence_etudiant`, `temoins_de_zero`, `verdict_presence_avec_temoin`, `avant`, `apres`, `elimines`, `temoins_elimines`, `nb_chaines`, `effet_resserrement`, `effet`. Le local `observer` devient une fonction locale de classe `Observer` ou une fonction statique équivalente ; `VUES` est un dictionnaire C# de fonctions. `zero_suppose` et les paramètres sont conservés.

## Cellules à porter

| Index source | Première ligne verbatim | Archétype | Équivalent .NET attendu |
|---:|---|---|---|
| 1 | `## 1. Le problème : une observation ne dit pas ce qu'elle mesure` | markdown | repris ; la cellule 0 (titre et navigation) reçoit le lien C# entrant |
| 3 | `# Espace fini d'hypotheses : latent et bruit dans [-LIMIT, LIMIT], trois vues d'observation.` | type central + démonstration | `LIMIT`, `VUES`, `candidats` avec boucle exhaustive latente puis bruit, `taille_univers` ; trois lignes, nombres et résultats de vue concordants, formatage natif .NET |
| 6 | `# Verdicts de presence et d'identification, quantifies sur les candidats.` | calcul + démonstration | constantes de verdict, `verdict_presence`, `verdict_identification` ; deux bornes puis cas incohérent, trois lignes. Seconde route par `SortedSet<int>` des latentes distinctes : `SetEquals`, puis concordance des verdicts `identifie`/`non_identifie` avec les cardinalités 1/>1 |
| 9 | `# Les six cas discriminants, calcules et compares aux verdicts attendus.` | démonstration | `evaluer`, cinq cas simples, ligne de révision ; six lignes calculées. Seconde route de révision : vérifier `apres.couples` inclus dans `avant.couples` et `elimines.Count == avant.couples.Count - apres.couples.Count` |
| 11 | `# Oracle independant : seconde implementation, ecrite autrement (produit cartesien, ensembles).` | oracle + balayage | `OracleIndependant` distinct de `Candidats` et des verdicts du modèle, comparaison exhaustive des configurations ; une ligne dont le compte est calculé |
| 14 | `# Exercice 1 - Ecrire le verdict de presence.` | exercice | `verdict_presence_etudiant`, `string?`, `// TODO etudiant`, retourne `null` ; conserver les six lignes imprimées |
| 16 | `# Contre-temoin : le candidat a latente nulle qui empeche la presence d'etre etablie.` | calcul | `temoins_de_zero`, deux bornes et hypothèse zéro ; trois lignes |
| 19 | `# Exercice 2 - Rendre le verdict de presence avec son contre-temoin.` | exercice | `verdict_presence_avec_temoin`, tuple nullable, `// TODO etudiant`, résultat `null` ; conserver quatre lignes |
| 21 | `# Revision d'evidence : la borne de bruit se resserre, l'observation reste la meme.` | démonstration + balayage | ensembles de couples, éliminés triés, témoins, verdicts et inclusion monotone sur toutes les chaînes ; six lignes |
| 24 | `# Exercice 3 - Mesurer l'effet d'un resserrement de borne sur les candidats et les verdicts.` | exercice | `effet_resserrement`, résultat nullable, `// TODO etudiant`, retourne `null` ; une ligne |
| 0 | `# Évidences résiduelles : présence, identification et révision sous hypothèses` | titre/navigation | titre source conservé, liens Python et Rust mesurés, ligne « Python — source du portage » ; conclusion finale adaptée en « Ce carnet C# rejoue le même fil pédagogique que son jumeau Python. » |

Les autres cellules markdown sont reprises à leur index et type. Les énoncés d’exercices remplacent les noms Python de constructions et de types par les objets effectivement déclarés en C# (`List<(int latent, int bruit)>`, `bool`, `null`, `VUES`, `Math.Abs`, `Enumerable`/boucles). Aucun littéral Python (`None`, `True`/`False`, `dict(`, `def `, `range(`) ne subsiste dans un commentaire C#. Les trois exercices restent des stubs compilables sans solution ajoutée ; les lignes « a completer » sont conservées.

## Amorce du spécifieur

Fichier exécuté : `D:/vllm/.tmp/cyc1345/lot42/Argumentation-06g_amorce.csx` ; sortie capturée dans `D:/vllm/.tmp/cyc1345/lot42/Argumentation-06g_amorce.out`. Exécution `dotnet-script` réussie après correction d’un type de tuple nommé ; BCL seule, aucune référence externe.

L’amorce établit la recherche exhaustive dans l’ordre latent puis bruit, les trois vues, les deux verdicts, la différence de candidats et les 78 chaînes de monotonie. L’oracle indépendant doit être effectivement recalculé dans le notebook C# : il ne suffit pas de recopier le compte de l’amorce. Les valeurs affichées doivent être calculées ; les valeurs d’acceptation ne sont pas des constantes de comparaison avec la sortie Python. Dans chaque cellule de démonstration, écrire une seconde route `// Exige : …` qui compare des calculs du jumeau, jamais le jumeau à une sortie Python, et ne bloque pas la modification d’un paramètre d’apprenant.

Sortie observée (33 lignes, verbatim depuis la nouvelle exécution de l’amorce) :

```text
Univers fini : 169 couples (latent, bruit)
Vue exacte du couple (2, -1) : 1
Vue de signe du couple (2, -1) : 1
borne=1 candidats=(1, 1), (2, 0), (3, -1) presence=etabli identification=non_identifie valeurs=1, 2, 3
borne=2 candidats=(0, 2), (1, 1), (2, 0), (3, -1), (4, -2) presence=indetermine identification=non_identifie valeurs=0, 1, 2, 3, 4
cas incoherent : incoherent
2,1,exact,faux         candidats=(1, 1), (2, 0), (3, -1) presence=etabli identification=non_identifie valeurs=1, 2, 3
2,2,exact,faux         candidats=(0, 2), (1, 1), (2, 0), (3, -1), (4, -2) presence=indetermine identification=non_identifie valeurs=0, 1, 2, 3, 4
0,0,exact,faux         candidats=(0, 0) presence=refute identification=identifie valeurs=0
2,0,magnitude,faux     candidats=(-2, 0), (2, 0) presence=etabli identification=non_identifie valeurs=-2, 2
2,2,exact,vrai         candidats=(0, 2) presence=refute identification=identifie valeurs=0
revision 2,2->2,1        elimines=(0, 2), (4, -2) presence=indetermine->etabli identification=non_identifie->non_identifie valeurs=1, 2, 3
confrontation modele / oracle independant : 546/546 configurations d'accord
Exercice 1 - etat courant du verdict de presence :
  2,1,exact,faux         verdict=a completer (attendu=etabli)
  2,2,exact,faux         verdict=a completer (attendu=indetermine)
  0,0,exact,faux         verdict=a completer (attendu=refute)
  2,0,magnitude,faux     verdict=a completer (attendu=etabli)
  2,2,exact,vrai         verdict=a completer (attendu=refute)
residu=2 borne=1 presence=etabli temoins de zero=
residu=2 borne=2 presence=indetermine temoins de zero=(0, 2)
residu=2 borne=2 zero_suppose=True candidats= (0, 2) presence= refute identification=identifie, valeurs=0
Exercice 2 - verdict de presence accompagne de son contre-temoin :
  2,2,exact,faux         a completer
  2,1,exact,faux         a completer
  2,2,sign,faux          a completer
candidats avant (borne=2) : (0, 2), (1, 1), (2, 0), (3, -1), (4, -2)
candidats apres (borne=1) : (1, 1), (2, 0), (3, -1)
elimines : (0, 2), (4, -2) dont temoins de zero : (0, 2)
presence : indetermine -> etabli
identification apres : non_identifie, valeurs=1, 2, 3
monotonie verifiee sur 78 chaines de bornes (emboitement croissant)
Exercice 3 - effet du resserrement (2,2)->(2,1) : a completer
```

Les 33 lignes de l’amorce correspondent aux 33 lignes produites par la source. Les nombres et verdicts concordent ; la mise en page des collections est volontairement .NET (parenthèses de tuple, sans crochets de liste, et suites de nombres jointes dans la cellule). Aucune forme Python n’est reconstruite par un utilitaire.

## Acceptation

- Les cellules restent 28, mêmes index et mêmes types. `using`, culture et types sont déclarés dans la première cellule de code, sans sortie propre ; chaque fonction reste dans la cellule qui l’explique.
- `CultureInfo.DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sont `InvariantCulture` dans la première cellule de code. Tout formatage explicite utilise `CultureInfo.InvariantCulture` ; aucune sortie ne porte `CS8632`. Les cellules d’exercice source 14, 19 et 24 commencent chacune par `#nullable enable` avant leur stub nullable.
- Les candidats sont calculés exhaustivement dans l’ordre latent croissant puis bruit croissant ; le bruit respecte `Math.Abs(bruit) <= borne`, l’hypothèse zéro ne garde que latent égal à zéro, et la vue s’applique à la somme. La vue inconnue ne doit pas produire silencieusement une valeur valide.
- Présence : vide → `incoherent`, tous non nuls → `etabli`, tous nuls → `refute`, mélange → `indetermine`. Identification : valeurs latentes distinctes triées, une seule → `identifie`, sinon `non_identifie` ; vide → `incoherent`.
- Chaque cellule de démonstration porte une seconde route `// Exige : …` ; l’oracle n’utilise ni `candidats` ni les verdicts du modèle. La comparaison porte sur les 546 configurations et doit être exécutée. Le balayage de monotonie calcule 78 chaînes ; les comptes sont dérivés du parcours, non recopiés.
- Les nombres et verdicts suivent la source ; les booléens, tuples, listes et records s’affichent selon .NET. Aucun formateur de compatibilité Python n’est ajouté. L’alignement de largeur 22 est gardé. Pas d’exposant scientifique dans les sorties mesurées ; aucune règle de réécriture d’exposant n’est requise.
- Les exercices 1, 2 et 3 sont des stubs compilables `// TODO etudiant`, non résolus, produisant `null` comme absence de résultat (et conservant leurs lignes d’état « a completer »). N’utiliser jamais `0` comme substitut à `null`.
- Aucune figure, aucun aléa, aucune lecture de fichier, aucun réseau et aucune mesure de temps : règles d’échelle et de tolérance sans objet ; aucune figure ajoutée.
- Lien entrant C# ajouté en fin de navigation Python ; navigation C# et ligne de source reprises suivant le Rust de cette page ; Rust non modifié ; une seule ligne du README complétée après le lien Rust.
- Fiche de paire : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, engines par côté avec C# « bibliothèque standard .NET seule », `implementation_independence: independent-rewrite`. `known_differences` cite l’affichage natif des tuples/booléens .NET et les différences d’idiome des collections.
- Test de changement d’entrée : modifier `borne` dans les deux appels de démonstration des bornes (par exemple de `1` à `2`) doit changer les candidats et les verdicts calculés ; aucun résultat affiché n’est utilisé comme valeur par défaut ou assertion de parité.
- Base mesurée : source blob `773f1b2c5131fb5931b75a8d5944e01933a91029`, commit d’introduction `a8df37b737338683ba0e44e87a1ef49858bd1a9f`, arbre du commit d’introduction `777138b2eec1d9b27c37e14a506a65dd07107165` ; arbre lu à HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec`. Le dépôt était détaché et contenait des fichiers non suivis préexistants, laissés intacts.
