# Lot Rust n°40 — vllm (30 décembre 2026)

**One page, not five.** Lot issue `CoursIA#35849`, leaf `CoursIA#35850` (SERRE-23 — la borne de Viazovska pour E8),
published 06:50Z and fed at 06:53Z (queue 400 → 401, sha `4141d1ec8515`). The batch size is not five because the
supply pool was read, page by page, and nine of the ten pages read on this slot are not portable — each for one
measured reason (list below). A tenth, Lean-19, passed the readings and was refused at its leaf by `pubx.py`:
its Rust twin is already in this lane's open PR #35599 and its target is one of the forty paths of another lane's
lot #35257. The lot issue was rewritten afterwards (06:52:55Z) to say exactly that.

| Page | Code cells | Printed chars | Draws | Figures | Rows its spec declares |
| --- | ---: | ---: | --- | --- | --- |
| SERRE-23 | 11 | 1 861 | `numpy.random.default_rng(42)`, 160 000 doubles (cell 8) | none | `la ligne 1 … déclaré` on cell 8 |

## What the page does, as read

SERRE-23 enumerates the points of E8 in the box `[-3, 3]^8` (5 764 801 candidates, bounds included), counts the
240 roots (112 in D8, 128 in the coset), gives the minimal squared norm, probes the covering radius on 20 000
random points, then chains the covolumes (Z8, D8, E8) and compares the density with `pi^4/384`, confronts the
theta series of E8 with the coefficients of E4 (`240 sigma_3(n)`), and re-enumerates section 2. It draws once
(cell 8), prints no figure, reads no file.

The spec declares: the draws are replayed **draw for draw** by `myia_nb::nprandom::default_rng(42)` then
`uniform(-1.5, 1.5)`, in the source's fill order (eight doubles per point); the enumeration is integer
arithmetic (the counts 2 882 401, 5 764 802, 112, 128, 240 are exact, no tolerance); the densities are the
source's closed forms in the source's order of operations (`math.pi**4 / math.factorial(4) * r**8`), never a
numerical integration; the three exercise cells stay stubs and print nothing; only the measured maximum
distance (cell 8) may differ by one numeric token.

## Two rules measured on this lot

1. **The `:dep` path has one `../` per directory** between the notebook and `MyIA.AI.Notebooks/`
   (`measure_dep.py`, 30/12 06:45Z, on `origin/main`: 46 twins carry the crate — 18 one level down with one
   `../`, 21 two levels down with two, 6 three levels down with three). The GOL-11 spec of lot 39 (#35843) had
   two `../` for a notebook three levels down; its body was patched at 06:46:42Z (`amend_35843.py`), three
   minutes after that grain had launched. `check40.py` now compares the path written in a spec with the depth of
   its target.
2. **A twin that is not on `origin/main` is not a free twin.** The claim search must be run on the **bodies and
   the comments** of the open issues, and with the **file name alone** — the form `pubx.py` uses. Measured
   30/12 07:00Z: the quoted full path answered "free" for thirty-three pages, three of which are claimed
   (Jauge-05, ML-07c, Dynamiques-04); the file-name form finds their claims. Searching the titles of the open
   issues misses both.

## The pages read and dropped (30/12 06:40Z → 07:05Z), one measured reason each

| Page | Reason |
| --- | --- |
| ANALYSE-20-Novikov-Conjecture | reads a PDF kept on the seat's disk (the printed SHA-256 needs that file) |
| Video-02-8-Modele-du-Monde-GLP | reads a tool of the repository, prints the interpreter's version, and is being renamed by another lane (#35327) |
| Search-09b-SpuriousMinima | every value comes from a conic solver (CLARABEL) |
| PhysiqueML-00-Revue-Mathematique | `torch.autograd`, LAPACK (SVD, `lstsq`), FFT |
| Lean-19d-Inference-Bayesian-Beta-Binomial | `scipy.stats.beta`, and numpy's `binomial`, which `myia_nb` does not carry |
| ML-07-Recommendation | sklearn's NMF, pandas tables |
| Drake-01-Propagation-Incertitude | `scipy.stats` (`loguniform`, `norm.ppf`, `poisson`) and `scipy.signal.fftconvolve` |
| QCResearch-05-Fifty-Two-Week-High | `yfinance`: a network download, no local data |
| TV-00a-RoPE-from-scratch | torch (tensors, Adam, autograd) for its whole training section |
| Lean-19-Detection-MIMO-Index | **claimed**: twin already in the open PR #35599 of this lane, target among the forty paths of the lot #35257 of `myia-po-2025:roo-extensions` |

The static pre-flight (`nb_coder_preflight.py`, reading of the import lines) had passed six of them: their
dependency comes through a helper module or an indented import. **The pre-flight has holes; the reading decides,
and the claim search runs before the reading.**

## Recipe

| Step | Script | What it does |
| --- | --- | --- |
| 1 | `mk_lot40.py` → `specs40.json`, `lot40.json` | the generator's entry and the lot's title and body (the measured facts) |
| 2 | the pinned generator | `nb_coder_blank_spec.py --repo <clone> --specs specs40.json --out draft --ref origin/main` (1 written, 0 refused) |
| 3 | `fixtag40.py` | the grain tag on line 2: `Grain: MED/notebook-rust -- lane myia-ai-01:vllm -- prev: MED/notebook-rust #35520` |
| 4 | `patch40.py` | inserts the `## Tolerances` table and the `## Interdits` block, adds the clauses read on the page |
| 5 | `check40.py` | replays `pubx.py`'s assertions, the `:dep` depth rule, then the gate's own reader (`parse_spec_tolerance_rows`, `_spec_one_row_kind`, `_declared_line_numbers` of the pinned harness) on every `## Tolerances` table |
| 6 | `publish_leaves.sh` | `pubx.py <cfg> parent`, then one `pubx.py <cfg> leaf <draft>` (under the lane's GitHub App identity) |
| 7 | `fix_lot40.py --apply` | rewrites the lot issue after the refused second leaf (title and body, from the state file) |
| 8 | the kit's `feed.py plan40.json --apply` | one line in the belt queue (400 → 401, sha `4141d1ec8515`) |

`patch40.py` replays byte for byte: re-running it on a fresh draft of the same source gives the published spec
except for the `arbre origin/main` stamp, which the generator writes at generation time (`fbaf8df53a` when the
spec was published, `764ac18606` when it was replayed; the source blob `536d4d4dfa09` is the same).

## The first attempt of the page, and the rule it measures

The grain #35850 failed at 07:08Z on the `rust-conformance` gate, cell 14: the twin printed
`  q^1 :  theta =   240    E4  =   240    ->  COINCIDE` where the source prints
`  q^1:  theta =   240    E4  =   240    ->  COINCIDE` — **one space too many, before the colon**. The
gate compares the exact text; the harness's own revision round moved the space to the other side
(`  q^:1  theta`) and the gate failed again, so the final notebook kept the first form.

The spec now gives the format character by character (`  q^k:  theta = …` — two spaces after the colon,
none before it, the numbers on five characters) and says that the layout of a printed line is not a value
that can be approximated: **when a line's layout is not a plain value, the spec must state it exactly**
(the same lesson as the .NET exponent width of the C# lots). The body was patched at 07:20:35Z
(`amend5.py`) and the grain was re-offered (`retry: 1`, 07:20:47Z).

The `## Tolerances` table of this page declares one numeric token of tolerance on the single line of
cell 8 (the measured maximal distance). It did not hide this failure: the gate caught a difference of one
space, not of one number.

## Three pages read by the last reader (30/12 07:10Z-07:15Z)

| Page | Reading |
| --- | --- |
| Dynamiques-04-Croissance-Stochastique | **claimed** (the Vibe lot #34654); its draws use `exponential`, which `myia_nb` does not carry |
| InfoQuant-05-Intrication-Liee-Bases-Produit-Inextensibles | free, but `rng.dirichlet(np.ones(6))` is not carried by the crate |
| Causalite-04c-Apprentissage-Causal-Anticausal | free, but it needs scipy's density and sklearn's logistic regression with sample weights |

None of them can be ported to `std` plus the replay crate, so the lot stays at one page.

## Not measured

- Whether `nprandom::default_rng(42)` reproduces the 160 000 doubles of cell 8 exactly: the verdict of
  #35850 will tell.
- Whether the maximal distance, computed in Rust over the same draws, lands on the same point (it is declared
  with one numeric token of tolerance).
- The second page of the intended batch (five): not published, and the lot body says so.
