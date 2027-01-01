# PyMC-07b — first critic round, and the correction it forced

**Grain**: `issue-36437-3a138046` (spec comment 8276860631), critic `glm-5.3-critic`, served by **MiniMax-M3.1-Flash** (failover notice in the run file: the nominal `sonnet` plan is exhausted — a cascade of budget substitutions, not an error). Started 08:41:45Z, finished 08:42:30Z (40.1 s), 22 237 prompt tokens, 2 313 completion tokens.

**Verdict**: `reject` — one finding, `cell 2`, severity `major`.

> « La propriété exigée au point (3) de la clause "Seconde voie" n'est pas entièrement vérifiée : "à incertitudes égales, les deux déplacements sont opposés et les deux incertitudes après match sont égales". Le code vérifie seulement l'égalité des déplacements opposés ; les deux assertions `sig_*_new * sig_*_new > ...` ne comparent jamais `sig_w_new` à `sig_l_new` et ne démontrent donc pas l'égalité des incertitudes finales. Il faut ajouter un contrôle effectif de cette seconde partie de la propriété. »

## The finding is exact, and the built notebook confirms it

Read from `live/runs/issue-36437-3a138046/nb_36437_built.ipynb`, cell 2, the grain's assertions are:

```rust
// A incertitudes egales, les deplacements sont opposes.
assert!(((mu_w_new - mu_w) + (mu_l_new - mu_l)).abs() < 1e-12);
// ... contraction ...
assert!((sig_w_new * sig_w_new - sig_w * sig_w * (1.0 - contraction_w)).abs() < 1e-9);
assert!(sig_w_new * sig_w_new > sig_w * sig_w * (1.0 - w));
assert!(sig_l_new * sig_l_new > sig_l * sig_l * (1.0 - w));
```

The equality of the two **final** uncertainties (`sig_w_new` vs `sig_l_new`) is indeed **absent**. The two variance-threshold assertions are about the contraction factor, not about the two final uncertainties — the critic is right, and the finding is not a false positive.

## Why the property holds, and what the spec now says

The page's two priors are equal (`sig_w = sig_l = 25/3`) and the closing formula is the same on both sides, so `sig_w_new` and `sig_l_new` are **bit-identical** — the equality is exact, not approximate. The source's own output confirms it: `GAGNANT : sigma 8.33 -> 7.19` and `PERDANT : sigma 8.33 -> 7.19`.

The amorce the lane measured carries the check (`cell_2.rs`, line 51):

```rust
assert!((mu_w_new - mu_w + (mu_l_new - mu_l)).abs() < 1e-9 && sig_w_new == sig_l_new);
```

So the **contract was ambiguous, not false**: the spec's clause (3) packed two properties into one sentence, and the grain implemented the first and left the second. The clause was therefore **patched in place** (comment 8276860631, version 2) to say, explicitly:

- the property holds **on this page, where the two priors are equal** (the sentence read as a general property of a match, which it is not);
- **the two halves are checked by two distinct assertions**;
- the equality of the final uncertainties is checked **by comparing `sig_w_new` with `sig_l_new`**, and an assertion that only compares the variances to a threshold (`sig_w_new * sig_w_new > …`) does **not** prove it.

## The lesson

A spec that states **two** properties in one clause will lose one of them. The clause was split into its two checkable halves, each with the form of the assertion that proves it.
