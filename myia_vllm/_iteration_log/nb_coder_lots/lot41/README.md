# C# lot n°41 — quatre pages avec un jumeau Rust et aucun jumeau C# (01 Jan 2027)

Lot issue `jsboige/CoursIA#36371` (ouvert 01/01 par la lane, à la demande du user : « relance une campagne
nb_coder »). Quatre `[SPEC-DRAFT]` en commentaire, un par carnet, puis un `[CLAIMED]`. Le lot reste ouvert (une PR
ne ferme pas un lot) ; la PR de la série écrit `Refs #36371`.

Ce lot suit le lot n°40 (`jsboige/CoursIA#36118`, série `CoursIA#36104`) et le format de lot du 30/12
(`gotcha-lot-spec-issue-format-20261230`) : une issue par lot, un `[SPEC-DRAFT]` par carnet, un `[CLAIMED]`.

## Une cible retirée après vérification — le conflit de revendication

`LANGLANDS-09-bsd-complete-varietes-abeliennes` faisait partie du lot au départ (sa spec a été rédigée et
**exécutée** par la lane : 48 lignes de sortie, identiques aux 48 lignes commitées de la source). Elle en est
**retirée** : la page est **déjà revendiquée** par la lane `myia-po-2025:roo-extensions` dans son lot ouvert
`jsboige/CoursIA#35932` (« C# standard · Vibe n°18 »), qui porte une spec `[SPEC-DRAFT]` pour
`LANGLANDS-09-bsd-complete-varietes-abeliennes-CSharp.ipynb` (commentaires 8221041017 du 30/12 12:35:47Z, puis
8252926381 du 31/12 11:39:35Z) et un `[CLAIMED]` qui la nomme (8255219273 du 31/12 13:25:16Z). Le commentaire de
spec de la lane a été **supprimé** de l'issue #36371 ; le retrait est **écrit** dans l'issue (commentaire `[NOTE]`
8270289831) et ici. Le fichier de spec est conservé dans ce dossier (preuve de conservation).

**Leçon de méthode, mesurée ce jour** : une recherche de revendication faite sur le **nom de base** de la page
(dans les titres des issues) **ne voit pas** une spec `[SPEC-DRAFT]` qui cite le **nom de fichier complet** de sa
cible dans le corps. La recherche qui tranche se fait sur le **nom exact du fichier cible** (`…-CSharp.ipynb`),
dans les **corps et les commentaires** de **tous** les lots C# ouverts — ici `#35932`, `#35933`, `#35797`.
Sans cette seconde passe, la lane aurait nourri une page déjà revendiquée par une autre lane.

## Les quatre pages (mesuré le 01/01 sur `origin/main`, clone en lecture seule `D:/Production/nbcoder/coursia-tapis`, HEAD `16f908959`)

| Page | Cellules | Code | Imports | Jumeau Rust | Jumeau C# |
|---|---|---:|---|---|---|
| ANALYSE-14-Euler-Navier-Stokes | 19 | 4 | — | oui | aucun |
| QC-Py-Cloud-09-OptionWheel | 22 | 6 | `math` | oui | aucun |
| Video-02-6-Video-Architecture-Licensing | 19 | 5 | — | oui | aucun |
| Complexity-03p-TroisCorps-PSPACE-ReductionTQBF | 35 | 9 | `fractions`, `math` | oui | aucun |

Census refait **sur le HEAD courant** : 3 327 carnets scannés (1 665 `-Python`, 544 `-Rust`, 844 C#), **61** pages
avec jumeau Rust et sans jumeau C#. `GameTheory-04l` a été **écarté** — un jumeau C# est apparu sur `main` depuis
le census de 00:0xZ (asymétrie #22267).

Aucune des quatre pages ne trace de figure, ne tire au hasard, ne lit de fichier, n'appelle le réseau et ne mesure
le temps (relevé automatique, cellule par cellule) — donc **aucune ligne de tolérance**.

## Les quatre spec ids (commentaires de l'issue)

- `ANALYSE-14-Euler-Navier-Stokes` — commentaire **8270220362**
- `QC-Py-Cloud-09-OptionWheel` — commentaire **8270106071**
- `Video-02-6-Video-Architecture-Licensing` — commentaire **8270110127**
- `Complexity-03p-TroisCorps-PSPACE-ReductionTQBF` — commentaire **<id_complexity03p>**

Autres commentaires : `[NOTE]` de retrait de `LANGLANDS-09` — **8270289831** ; `[CLAIMED]` — **8270290470**.

## Ce que la relecture de la lane a mesuré (indépendamment des rédacteurs)

Les quatre specs ont été rédigées par des sous-agents (modèle léger), puis **relues par la lane** : comparaison
**sorties commitées de la source** contre **sorties de l'amorce exécutée**, ligne à ligne ; recherche des lignes
commitées **absentes** de la spec ; mesure des barres de navigation, des lignes de `README` et des fiches de paire
sur `origin/main` ; relecture **byte-identique** des commentaires postés (sha12 `8da9421b8b3b` pour `QC-Py-Cloud-09`,
`c1b17afb9785` pour `Video-02-6`).

1. **Sorties** : `QC-Py-Cloud-09` 17/17, `Video-02-6` 17/17, `ANALYSE-14` 8/8, `LANGLANDS-09` (retirée) 48/48 —
   identiques caractère par caractère ; **0** ligne commitée absente d'une spec.
2. **Prémisses fausses du brief, corrigées par les rédacteurs et vérifiées** : `ANALYSE-14` a **trois cellules
   d'exercice** (11, 13, 15) et un exemple guidé (9) — le brief annonçait « aucune cellule d'exercice » ;
   `Video-02-6` n'a **aucune** importation, aucune figure, aucun tirage, aucun disque, aucun réseau, aucune horloge ;
   `QC-Py-Cloud-09` n'importe que `math` — donc **BCL seule**, pas de MathNet (contrairement aux cinq jumeaux C#
   voisins du dossier, tous based sur numpy).
3. **Séparateur décimal** : la source de `QC-Py-Cloud-09` garde la **virgule française dans la prose** de sa cellule 5
   (« 44,3 % ») alors que sa **sortie affichée** porte le point (`44.3%`) ; le jumeau Rust de cette page a mis le point
   dans la prose — le jumeau C# **suit la source** et la divergence est documentée.
4. **Preuve d'exécution** : chaque spec contient un bloc « Sortie observée » **verbatim** de l'amorce exécutée
   (`dotnet-script`, SDK .NET 10.0.116, runtime .NET 10.0.16) ; les `.out` sont versionnés ici.

## La campagne et ses bornes

La lane a relancé ce lot **sur demande du user**, l'hôte étant à la limite ROUGE/ORANGE (15,1 Go disponibles au
départ du cycle) : la file est alimentée **deux grains à la fois** (le plafond que le launcher épinglé retient sous
ORANGE : `--orange-max-active 2`, `SWIFT_GATE_ORANGE_STARTS=1`), **un départ par 300 s**, les deux grains restants
seulement si les disponibles remontent, **arrêt immédiat sous 13 Go disponibles**. Le verdict mémoire est l'organe de
Maintenance ; la lane ne le contourne pas.

Le tapis était **affamé** (`PENDING-EMPTY`, 425 lignes historiquement nourries, 0 en file) : ce lot est
l'approvisionnement. Les autres lots ouverts (`#35721`, `#35732`, `#35932`) appartiennent à d'autres lanes (claim et
livraisons datés) — **pas nourris** par cette lane.

## Recette, dans l'ordre

| Étape | Artefact | Ce qu'elle fait |
|---|---|---|
| 1 | `lot41_body.md` | le corps de l'issue de lot : faits mesurés, quatre cibles, règles répétées, cadence de la campagne |
| 2 | `spec_analyse14.md`, `spec_qc09.md`, `spec_video026.md`, `spec_complexity03p.md` | les quatre corps `[SPEC-DRAFT]`, verbatim comme postés |
| 3 | `withdraw41.md` | le `[NOTE]` de retrait de `LANGLANDS-09` (conflit de revendication) |
| 4 | `claim41.md` | le `[CLAIMED]` : la lane, le lot, les quatre chemins cibles |
| 5 | `feed41.py` | les lignes de file (`wave1` = `ANALYSE-14` + `Video-02-6`, `wave2` = `QC-Py-Cloud-09` + `Complexity-03p`), dédup par `#<issue>:<notebook>` |

Avant l'offre : `nb_coder_leaf_check.py --issue 36371 --repo jsboige/CoursIA --checkout
D:/Production/nbcoder/coursia-tapis --lane myia-ai-01:vllm` → **`feedable: true`**, `last_marker` = `[CLAIMED]
myia-ai-01:vllm`, sans motif de rejet.

## Non mesuré

- Si les quatre grains passent le critique et les portes : les verdicts ne sont pas lus au moment de ce fichier.
- Le démarrage effectif des grains : subordonné au verdict mémoire de l'organe de Maintenance (ROUGE au moment de
  l'alimentation de la file) — la file est prête, le démarrage n'est pas acquis.
