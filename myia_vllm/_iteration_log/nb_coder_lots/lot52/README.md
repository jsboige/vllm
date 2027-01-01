# Lot C# n°52 — cinq jumeaux C# (01/01/2027, 22:00Z)

Lot issue `jsboige/CoursIA#36559` (ouvert par la lane `myia-ai-01:vllm` à 22:00:59Z). Cinq `[SPEC-DRAFT]`
en commentaire, un `[CLAIMED]`, cinq lignes de file. Le lot reste ouvert (une PR ne ferme pas un lot) ; la PR de
la série écrira `Refs #36559`.

Ce lot vient après le lot Rust n°51 (`CoursIA#36541`, 20:49Z) : **l'alternance est respectée** (Rust, puis C#).

## D'où viennent les cinq cibles

Census sur `origin/main` = `73ee3a6af409` (clone en lecture seule `D:/Production/nbcoder/coursia-tapis`) :

- 1 670 pages Python, **969 sans jumeau C#** après filtrage des titres de PR ouvertes ;
- **9** de ces pages sont en bibliothèque standard seule **et** sans figure **et** sans exercice de code — les
  cinq retenues y sont ;
- 124 cibles sont déjà revendiquées par les lots de la lane (`lot*/` : chemins `-Rust` et `-CSharp`).

Les pages voisines qui ont déjà un jumeau C# (`GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp`,
`App-25-RushHour-Admissible-Astar-CSharp`) sont des **pages distinctes** : elles ne bloquent pas ces cibles.

## Les cinq cibles et leur mesure d'amorce

Amorce : une `.csx` par cible, rejouée par `dotnet-script` (SDK .NET 10.0.116, runtime 10.0.16) — **0 erreur,
sortie d'erreur vide** pour les cinq. Les `.csx` et les `.out` sont versionnés ici (`outils/`).

| Cible | Cellules | Code | Lignes comparées | Écarts | Tolérances |
|---|---|---|---|---|---|
| GameTheory-04l-Complexite-PPAD | 10 | 4 | 18 | 2 (mise en page) | 2 (cellules 6 et 8) |
| SERRE-11-corps-quadratiques-reciprocite-quadratique | 20 | 7 | 16 | **0** | 2 (cellules 6 et 16, branches mortes) |
| App-25b-Base-Motifs-RushHour | 19 | 8 | 29 | 24 (durées + 3 formes de la valeur nulle) | 6 (cellules 4, 8, 11, 14, 16, 18) |
| SC-07b-ERC20-Invariant-Verification | 16 | 6 | 62 | **0** | aucune |
| Audio-06-3-Diffusion-Comparison-A-vs-B | 17 | 1 | 24 | 1 (`421.0` → `421`) | 1 (cellule 8) |

**Aucun écart de valeur** dans les cinq cas : les écarts portent sur la mise en page (collection rendue à la
.NET) ou sur une **durée d'horloge**, non reproductible.

## Ce que les rédacteurs ont mesuré (et qu'il faut savoir)

1. **La règle du 31/12 d'abord** : « les nombres et les verdicts sont ceux du Python, pas la mise en page ». Aucune
   des cinq specs ne demande une classe utilitaire qui réimprime une structure Python ; les seules aides admises
   sont des **formats de nombre**.
2. **Le tirage aléatoire de SC-07b n'atteint aucun nombre imprimé** : mesuré sur neuf graines (42, 0, 1, 7, 13,
   123, 12345, 999999, `int.MaxValue`), les six valeurs affichées ne changent pas — la cellule reste comparable
   caractère par caractère, et le jumeau garde `Random(42)`.
3. **Le tirage de SERRE-11 non plus** : la cellule 3 compte des paires « bien définies », dont le total ne dépend
   pas du tirage ; vérifié sur six graines.
4. **Les exercices de SERRE-11 ne sont pas des stubs dans la source** : les trois cellules d'exercice (15, 16, 17)
   **calculent et affichent** un résultat mesuré. La spec les porte **en code** (comme le jumeau Rust de la page et
   le jumeau C# de SERRE-13), et écrit noir sur blanc la variante « stub » si le coordinateur la préfère.
5. **Piège C# mesuré sur SERRE-11** : `D % 4` vaut `1` en Python pour `D = -3`, `-1` en C#. Sans un helper `mod`
   (signe du diviseur), l'amorce s'arrête sur `Discriminant invalide : -3.` — la spec pose l'exigence de seconde
   route sur les cellules 3, 6, 9, 12, 15 et 17.
6. **Piège C# mesuré sur Audio-06-3** : `Math.Round(0.695, 2)` vaut **0.7** en .NET, là où Python donne `0.69`. Les
   contrôles « Exige » doivent passer par `ToString("F2", InvariantCulture)`.
7. **Piège C# mesuré sur App-25b** : la page **mesure le temps** (construction, recherche, isolement). Ces lignes
   sont en tolérance — la spec le dit cellule par cellule.
8. **La nav de SERRE-11** : la page ne possède **pas** de jumeau Rust ; le lien `[Version C#]` est donc ajouté en
   fin de barre, séparé par ` | `.

## Recette, dans l'ordre

| Étape | Artefact | Ce qu'elle fait |
|---|---|---|
| 1 | `body.md` | le corps de l'issue de lot : faits mesurés, cinq cibles, règles |
| 2 | `specs/*.md` | les cinq corps `[SPEC-DRAFT]`, verbatim comme postés |
| 3 | `claim.md` | le `[CLAIMED]` : la lane, le lot, les cinq chemins cibles |
| 4 | `outils/feed_lot52.py` | les cinq lignes de file (déduplication par `#<issue>:<notebook>`) |
| 5 | `outils/*_amorce.csx`, `outils/*_amorce.out` | les amorces rejouées et leurs sorties (preuve) |

Avant l'offre : `nb_coder_leaf_check.py --issue 36559 --repo jsboige/CoursIA --checkout
D:/Production/nbcoder/coursia-tapis --lane myia-ai-01:vllm` → **`feedable: true`**, `last_marker` =
`[CLAIMED, myia-ai-01:vllm]`, `reject_reason` = null.

## Après la publication — mesuré par la lane

- Commentaires de spec : 8291959576 (GameTheory-04l), 8291960251 (SERRE-11), 8291960942 (App-25b), 8291961588
  (SC-07b), 8291962235 (Audio-06-3) ; `[CLAIMED]` : 8291967000 (22:01:26Z).
- Cinq lignes déposées à 22:02:17Z ; `queue_line_check.py` → **5/5 passent, 0 refus** ; le chargeur du scheduler
  accepte les cinq (`line_defect` → OK).

## Non mesuré

- La convergence des cinq grains (ils démarrent dans le cycle suivant) et les verdicts du critique.
- La livraison des jumeaux C# (une PR de série, `Refs #36559`).
