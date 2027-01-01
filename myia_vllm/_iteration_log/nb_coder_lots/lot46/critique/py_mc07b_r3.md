# PyMC-07b — second critic verdict (round 3), and the spec's version 3

**Grain**: `issue-36437-3a138046`, spec comment **8276860631**. The driver ran four internal rounds (`nb_36437_built.r0` … `r3`, 08:39:37Z → 08:46:10Z) and had the critic judge the last build: started 08:48:51Z, finished **08:49:33Z** (39.5 s), `glm-5.3-critic` served by **MiniMax-M3.1-Flash** (failover notice in the run file), `prior_round 3`. The grain ended `failed` / `verify-reject` at 08:49:36Z (910.3 s).

**Verdict**: `reject` — two findings, `cell 2`, both `major`.

> 1. « L'assertion obligatoire « sig_w_new = sig_l_new » manque. L'Acceptation exige explicitement que l'égalité des incertitudes finales soit vérifiée en comparant `sig_w_new` à `sig_l_new`, et précise que cette assertion est distincte de celle vérifiant l'opposition des déplacements. Les bornes et contrôles portant sur les variances ne remplacent pas cette comparaison. »
> 2. « Les assertions de « seconde voie » sur la variance comparent encore le résultat à son propre calcul algébriquement réécrit : `sig_w_new²` a été obtenu avec `sig_w² * (1 - (sig_w²/c²)*w)`, puis comparé à `sig_w² * (1 - ((sig_w/c)²)*w)`, et de même pour le perdant. Le changement d'ordre des opérations ne constitue pas une voie indépendante et viole l'Acceptation ainsi que la convention interdisant de comparer un résultat à son propre calcul réécrit. Ces assertions doivent être supprimées ou remplacées par une propriété réellement indépendante ; la correction annoncée au tour précédent ne règle donc pas le constat initial. »

## The cause is timing, not a misunderstanding: the rounds ran on the first text

The spec's version 2 (the equality `sig_w_new` / `sig_l_new` clause) was patched on comment 8276860631 at **08:43:58Z** — while the grain, started 08:34:26Z, was in its repair rounds with the **version 1** text already in its prompt. The critic reads the live comment, so it judged with version 2. Measured on the five builds of the run: `sig_w_new == sig_l_new` is **absent from all of them** (`nb_36437_built.r0` … `r3` and the final). The grain was never told.

## What the build carried, read from `nb_36437_built.ipynb` cell 2

```rust
let sig_w_new = (sig_w * sig_w * (1.0 - (sig_w * sig_w / (c * c)) * w)).sqrt();
assert!(((mu_w_new - mu_w) + (mu_l_new - mu_l)).abs() < 1e-12);
let contraction_w = (sig_w / c) * (sig_w / c) * w;
assert!((sig_w_new * sig_w_new - sig_w * sig_w * (1.0 - contraction_w)).abs() < 1e-9);
assert!(sig_w_new * sig_w_new > sig_w * sig_w * (1.0 - w));
assert!(sig_l_new < sig_l);
```

The opposition of the mean shifts is asserted (finding 1's first half holds). Both findings of the round are exact: no `sig_w_new` / `sig_l_new` comparison, and the variance line compares `sig_w_new * sig_w_new` with `sig_w * sig_w * (1.0 - contraction_w)` where `contraction_w = (sig_w / c) * (sig_w / c) * w` — the same formula as the computation, written in another order.

## Spec version 3 (comment 8276860631, 08:59:41Z, 15 404 chars)

The « Seconde voie » clause gains a named forbidden form and the exact assertions expected:

- **forbidden**: comparing `sig_w_new * sig_w_new` to `sig_w * sig_w * (1.0 - contraction_w)` (or any rewrite such as `sig_w * sig_w * (1.0 - ((sig_w / c) * (sig_w / c)) * w)`) — the result against its own rewritten computation; those two variance assertions are to be **removed**;
- the second route for the uncertainties is clauses (3) and (4) alone: `assert!(sig_w_new == sig_l_new);` written literally, and `assert!(sig_w_new < sig_w);`, `assert!(sig_l_new < sig_l);`; the threshold `assert!(sig_w_new * sig_w_new > sig_w * sig_w * (1.0 - w));` may stay as a bound but does not replace (3).

## Re-offered

`verify-reject` is a content verdict, not a transient one: the feeder's `auto_retry` does not touch it (`nb_coder_feeder.py` l.539-544 — transient verdicts only), it only counts the streak (`FED-GRAIN-ENDED 36437 failed verify-reject (streak 1/5)`, 08:50:41Z). The lane therefore deposited one line for PyMC-07b with **`"retry": 1`** (grain at `retry` 0) in `pending.jsonl` at **08:59:54Z** (`feed_pymc_retry.py`, line accepted by the live scheduler's closed loader, sha256 `15cff2637810`). The feeder re-offers a line whose `retry` exceeds the grain's.

## The lesson

An amendment posted to a spec comment **while the grain runs** reaches the critic before the grain: the next verdict then measures a divergence the grain had no way to know. For a defect that needs a new spec text, the repair is the next generation (`retry` N+1), not a hope that the current run sees the patch. And when a clause forbids « comparing an expression to itself », name the shape that was found in the build — the general phrase did not stop the rewrite.
