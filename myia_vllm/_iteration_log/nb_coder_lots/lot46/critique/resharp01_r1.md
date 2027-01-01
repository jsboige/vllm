# Resharp-01 — refus du critique, tour 0 (run `issue-36437-9f2a4bd3`, 09:26:30Z)

Grain `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Rust.ipynb`, spec commentaire
`8277607406` (v1), amorce exécutée (5 cellules identiques à l'octet), `prior_round: 0`.
Verdict `reject` — 4 constats : 3 `major` (cellules 1, 3, 5), 1 `minor` (cellule 9).

## Constats (verbatim, tronqués au trait)

- **major, cellule 1** — « Le `panic!` a bien été retiré, mais la garde de `Regex::new` utilise maintenant
  `assert!(false, "motif de base invalide : {}", e)`. La clause Acceptation/Interdits de la spec est
  explicite : “La source n'a pas d'assertion d'exécution : le jumeau n'en ajoute pas (aucun `assert!`)”.
  C'est de plus une macro qui fait échouer le carnet dans un bras `Err` que le tour précédent demandait
  de traiter par une valeur neutre (“pour un bras de `match` impossible, rends une valeur neutre”).
  Remplacer par un traitement neutre (par exemple `Regex::new(...).ok()` / `match` renvoyant
  `Option<Regex>`, puis `if let Some`) sans changer les sorties du cas valide. »
- **major, cellule 3** — même défaut : `Err(e) => assert!(false, "motif de presence invalide : {}", e)` ;
  traiter par une valeur neutre (`Option<Regex>`), sorties du cas valide inchangées.
- **major, cellule 5** — même défaut : `Err(e) => assert!(false, "motif 5 avant 7 invalide : {}", e)` ;
  valeur neutre (`Option<Regex>`), sorties inchangées.
- **minor, cellule 9** — le commentaire d'indice dit encore `renvoyer True si et seulement si a precede b`
  (graphie Python) au lieu de `true` ; remplacer `True` par `true`.

## Ce que le grain avait écrit (cellules 1, 3, 5)

Le grain a enveloppé la compilation dans un `loop` pour sortir un `Regex` :

```rust
let motif_base = loop {
    match Regex::new(r"[1-9]{9}") {
        Ok(m) => break m,
        Err(e) => assert!(false, "motif de base invalide : {}", e),
    }
};
```

## Ce qui a été fait

- La spec v1 disait « `Err(e) => panic!("… : {}", e)` est la garde d'entrée » (et « aucun `assert!` ») :
  deux clauses que le grain a reconciliées en remplaçant `panic!` par `assert!(false, …)` (le tour
  précédent, dans le même run, demandait une valeur neutre). `panic!` est en fait interdit par la même
  spec à la clause « Aucun `panic!` … (garde admise) » — le grain l'a retiré mais pas assez.
- **Spec patchée en v2 (commentaire `8277607406`, 09:29:35Z)** : le bras d'erreur de `Regex::new` est
  traité par `Regex::new(...).ok()` puis `if let Some(nom) = nom { … };` — modèle rust écrit dans la
  spec pour `motif_base`, `motif_presence`, `motif_5_avant_7` ; `panic!`, `assert!` (y compris
  `assert!(false, …)`, `debug_assert!`), `loop { match … break … }` interdits ; commentaire de la
  cellule 9 : `// TODO : renvoyer true si et seulement si a precede b dans la ligne.`
- `outils/feed_resharp_retry1.py` (`"retry": 1`, grain retry 0) a été écrit et validé à sec
  (sha `7aae0eac1478`) mais **pas déposé** : le run `9f2a4bd3` a enchaîné son tour de réparation dans le
  même run.

## Tour 1 : réparé et approuvé (09:30:49Z)

- Le `verify-36437.json` du run a été réécrit par le tour 1 : `verdict: approve`, `prior_round: 1`,
  0 constat (`finished: 2027-01-01T09:30:49+00:00`, servi par `deepseek-flash`). Le grain est resté
  `running` dans l'état entre les deux tours (intégration et poussée de branche après l'approve).
- Forme réparée dans le carnet construit, mesurée : cellule 1 `let motif_base = Regex::new(r"[1-9]{9}").ok();`
  puis `if let Some(motif_base) = &motif_base { … };` ; cellules 3 et 5 : `let motif_presence = Regex::new(&format!(…)).ok();`
  et `let motif_5_avant_7 = … .ok();` suivis de `if let Some(nom) = &nom { … };` ; cellule 9 :
  `// TODO : renvoyer true si et seulement si a precede b dans la ligne.` Plus aucun `assert!`, `panic!`
  ni `loop { match … break … }`.
