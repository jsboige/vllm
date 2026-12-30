# Lot C# n°36 — `Serre100` : SERRE-02, 09, 21, 25, 26

Recette reproductible du huitième lot C# de la lane `myia-ai-01:vllm`
(après les lots n°33, n°34, n°35 : `myia_vllm/_iteration_log/nb_coder_lots/`).

**Publié le 30/12 00:40Z** — lot `jsboige/CoursIA#35740`, feuilles `#35741` (SERRE-02),
`#35742` (SERRE-09), `#35743` (SERRE-21), `#35744` (SERRE-25), `#35745` (SERRE-26) ;
claims posés sur chaque feuille ; cinq lignes de file écrites en une seule
écriture atomique (`queue.jsonl` 380 → 385 lignes, sha256 `c8682fff9a2f…`) ;
les cinq grains sont partis entre 00:42:18Z et 00:50:47Z.

## Ce que ce lot change par rapport au lot n°35

C'est le **premier lot `from_scratch`** de la lane : chaque source calcule avec la
bibliothèque standard Python seule, mais **trace une figure `matplotlib`** (une cellule
de figure par carnet). `matplotlib` n'est pas qualifié sur la carte
`docs/reference/dotnet-ecosystem-map.md` (règle « bibliothèque SOTA d'abord »,
CoursIA #34786) : la carte donne pour le tracé le pattern SVG inline `PlotSvg`, zéro
NuGet. Les specs sont donc déclarées `from_scratch: true` — accrétion, BCL seule —,
ce qui oblige le générateur épinglé `1a9ef9af` à écrire une **section « Amorce du
spécifieur »** que la lane doit remplir et **exécuter une fois** sous `.net-csharp`
avant que la page parte au codeur.

| Fichier | Rôle |
|---|---|
| `mk_lot36c.py` | rend les cinq specs (harnais épinglé, `nb_coder_blank_spec.render_body`) dans `draft/<key>.md` |
| `amorce/<key>.csx` | l'amorce de chaque feuille, exécutée une fois le 30/12 sur ce siège (noyau `.net-csharp`, SDK .NET 10.0.116, dotnet-interactive 1.0.712001) ; sorties observées dans le texte de la spec |
| `lot36c_body.md` | le corps de l'issue de lot (mesures, conventions, conditions) |
| `lot36c_measure.json` | les mesures par carnet (cellules, code, imports, objets nommés, mots réservés, pièges) |
| `pubx36c.py` | publie l'issue de lot, puis chaque feuille (issue + claim + mise à jour du lot) ; idempotent via `lot36c.state.json` |
| `queue36.py` | écrit les cinq lignes de file en une seule écriture atomique (relecture du vivant, sauvegarde, copie validée par `load_queue`, `os.replace`) |
| `check36.py`, `dry36.py` | contrôles des brouillons (sections obligatoires, figure présente, pas de chemin local) et recherche des issues ouvertes nommant déjà chaque cible |

## Les quatre pièges, tous mesurés

1. **La cellule de figure est tapée « préambule »** par le générateur quand sa
   première ligne est un `import` (règle « import en tête »), ce qui fait porter
   l'import en tête du jumeau et **perdre la figure et ses impressions** : c'est le cas
   de SERRE-09, 21, 25 et 26. Les specs forcent ces cellules en « porté entièrement »
   (`force_solved`).
2. **La route `from_scratch` refuse la spec sans drapeau** : sans `from_scratch: true`,
   le générateur s'arrête sur « à qualifier d'abord — racines tierces sans ligne
   Bibliothèques NuGet : matplotlib ».
3. **L'amorce a des trous à remplir** (`<2 ou 3 déclarations…>`, `<la ou les lignes…>`,
   `<pages learn.microsoft.com…>`) : le script les remplace par les lignes mesurées,
   sinon la page part au codeur sans amorce exécutée.
4. **Défaut du lot n°35 à ne pas reproduire** : le lot 35 a publié le marqueur
   `(_after_BCL_)._seule` dans ses cinq specs (le `.replace` du script ne correspondait
   pas). `pubx36c.py` refuse un corps qui contient encore `(_after_BCL_)`.

## Ordre des gestes

```bash
PY=/d/cycle-sc21/venv-py/Scripts/python.exe
$PY -X utf8 mk_lot36c.py /d/Production/nbcoder/coursia-tapis     # -> draft/*.md, lot36c.json
$PY -X utf8 check36.py                                          # contrôles des brouillons
$PY -X utf8 dry36.py                                            # + recherche des cibles déjà nommées
$PY -X utf8 pubx36c.py lot36c.json parent
$PY -X utf8 pubx36c.py lot36c.json leaf draft/s02.md             # x5 (issue + claim + mise à jour du lot)
$PY -X utf8 queue36.py                                          # cinq lignes de file, écriture atomique
```

`gh auth switch -u jsboige` avant chaque écriture ; les requêtes se font par `gh api`
(REST, jamais GraphQL) ; le script ne lit jamais une clé et n'écrit aucun chemin local
dans un corps publié.
