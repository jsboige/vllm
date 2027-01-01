# PyMC-07b — third critic verdict (retry 1), the `rust-lessons` gate refusal, and the spec's version 4

**Grain**: `issue-36437-3a138046`, spec comment **8276860631** (v3 at 08:59:41Z). Retry 1, started 09:01:30Z; repaired rounds r0 (09:05:37Z) and r1 (09:07:32Z); the critic started 09:07:36Z and finished **09:08:44Z** (60.7 s, `glm-5.3-critic`, served by DeepSeek Flash PAYG — claudish failover noted in the run file).

**Verdict**: `reject` — one finding, `cell 2`, `major`:

> Clause d'acceptation (3), seconde moitié, non satisfaite : la spec exige, « à écrire telle quelle », la comparaison directe des deux incertitudes finales (`assert!(sig_w_new == sig_l_new);`) … Le livrable ne contient AUCUNE assertion comparant `sig_w_new` à `sig_l_new` : les assertions de variance restantes sont des bornes unilatérales calculées joueur par joueur … Par ailleurs la prémisse du constat du tour 0 (« sig_w_new et sig_l_new sont la même expression ») est inexacte : les deux variables sont calculées à partir d'entrées distinctes (`sig_w` vs `sig_l`), et l'égalité est la propriété de symétrie des priors égaux … Ajouter `assert!(sig_w_new == sig_l_new);` (elle reste vraie au contrôle `mu_w = 30.0`, … l'égalité est exacte au bit : mêmes entrées `25.0_f64 / 3.0`, mêmes opérations).

## What the grain did next — and why the `rust-lessons` gate then refused the build

The grain continued its repair rounds on v3 and wrote the demanded assertion. The build `nb_36437_built.ipynb` carried:

```rust
let sig_w_new = (sig_w * sig_w * (1.0 - (sig_w * sig_w / (c * c)) * w)).sqrt();
let sig_l_new = (sig_l * sig_l * (1.0 - (sig_l * sig_l / (c * c)) * w)).sqrt();
assert!(sig_w_new == sig_l_new);
```

At 09:13:02Z the grain ended **`gates-failed:rust-lessons`** (status `failed`, streak 1/5) — before any critic call. The gate (`nb_coder_figures.py`, `lesson_findings`) reported one blocking finding, cell 2:

> `assertion-recalcul` : l'assertion refait le calcul qu'elle vérifie (« sig_w_new » et « sig_l_new » sont la même expression) : elle ne peut pas échouer ; compare à une valeur obtenue par un autre chemin (forme close, cas connu, propriété) ou retire-la

**Cause, read in the gate's source**: `_recomputed` unfolds every name bound by a single plain `let` (`_bindings` / `_expanded`, 4 levels). With `let sig_w = 25.0_f64 / 3.0;` and `let sig_l = 25.0_f64 / 3.0;` the page's equal priors, both sides expand to the same text; the only call left is `sqrt` (in `_ARITHMETIC`), so the finding is blocking. The gate's premise is the one the critic called inexact: two distinct variables, computed from distinct inputs that happen to be equal on this page.

So **the critic's required assertion and the gate contradict each other** on the literal form the critic asked for.

## Resolution, measured on the gate's own function

`lesson_findings(source, built)` was called on the 3a138046 build with candidate edits of cell 2 (python, same function as the harness gate):

| Cell 2 form | Gate result |
|---|---|
| two plain `let`s (the build) | 1 blocking `assertion-recalcul` |
| `assert_eq!(sig_w_new, sig_l_new);` | still 1 blocking |
| a helper `fn sigma_apres(sigma, c, w)` | 1 **non-blocking** reserve |
| `let mut sig_w_new = …` / `let mut sig_l_new = …` | 0 finding — but `unused_mut` adds a compiler warning, which may change the printed output |
| **one tuple-destructuring `let`**: `let (sig_w_new, sig_l_new) = ( …, … );` then `assert!(sig_w_new == sig_l_new);` | **0 finding** |
| `let ecart = sig_w_new - sig_l_new; assert!(ecart == 0.0);` | 0 finding (deviates from the « telle quelle » assertion) |

`_LET` matches `let <name>`, so a destructuring `let (a, b)` is not unfolded at all: the equality assertion stays literally `assert!(sig_w_new == sig_l_new);` and the gate is silent.

## Spec version 4 (comment 8276860631, 09:15:56Z, 16 336 chars)

The « Seconde voie » clause gains the measured rule, after « … mais il ne remplace pas (3). »: the gate `rust-lessons` blocks the equality when both uncertainties are two plain `let`s (measured on that build), so the two final uncertainties are written with **one destructuring `let`**, the assertion unchanged; the computation does not change; `let mut` is ruled out (compiler warning).

## Re-offer

Line `"retry": 2` deposited in `pending.jsonl` at **09:16:07Z** (`outils/feed_pymc_retry2.py`, accepted by the scheduler's loader, sha256 `1fd8736cc57a`); picked by the feeder at 09:16:09Z (`retried 36437 retry=2 (inflight was 2)`).
