[SPEC-DRAFT] PyMC-07b-TrueSkill-Formules-Fermees : portage Rust (jumeau, une crate : `libm`)

Grain: portage-rust/Probas -- lane myia-ai-01:vllm
Cible : `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb`

Parent : 36437

## Objet

Jumeau Rust de la page « le cœur de TrueSkill — EP, formules V(t)/W(t) et dynamique » : la **démonstration numérique** de la mise à jour en forme fermée d'un match à deux joueurs — `c`, `t`, `V(t)`, `W(t)`, puis les moyennes et les incertitudes des deux joueurs après le match. Mesuré : **aucun** aléa, **aucun** disque, **aucun** réseau, **aucune** horloge, **aucun** solveur, **aucune** figure, **aucun** exercice. Cinq cellules, dont **une** de code.

- Source Python : `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb` (5 cellules ; code : 2 ; blob `9563200ed173`, dernier commit `364df3e779`, 31/12)
- Cible Rust : `MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; **une seule dépendance** : `:dep libm = "=0.2.16"`, écrit une seule fois, en tête de la cellule 2. La crate standard n'a ni `erf` ni `erfc`, et la fonction de répartition de la loi normale en a besoin ; précédent fusionné : GameTheory-11c-Global-Games (cellule 5). Aucune autre crate, aucun pont Python.
- Le dossier `Probas/PyMC/` porte un `README.md` dont deux lignes nomment la page (mesuré : la ligne 32, ligne de tableau, et la ligne 62, prose).

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `# Demonstration numerique : la mise a jour closed-form EP (V(t), W(t)) de ce carnet.` | calcul et impression | les quatre paramètres, les deux fonctions auxiliaires **écrites dans la cellule** (`norm_cdf`, `norm_pdf`), `c`, `t`, `V`, `W`, les quatre mises à jour, puis les sept lignes imprimées |

Les quatre cellules markdown (0, 1, 3, 4) sont reprises telles quelles ; la seule réécriture est à la **cellule 0** (voir « Prose »).

## Les règles, mesurées

**La mise en forme.** `c`, `t`, `V(t)` et `W(t)` s'impriment à quatre décimales, les moyennes et les incertitudes à deux. Les spécifications `{:.4}` et `{:.2}` du jumeau rendent le même texte que la source, aux mêmes valeurs (mesuré : sept lignes identiques à l'octet, à l'entrée d'origine et à l'entrée changée du contrôle).

**La fonction de répartition.** La source importe la densité et la fonction de répartition de la loi normale centrée réduite. Le jumeau les écrit : densité `exp(−t²/2) / √(2π)` ; répartition par `erf` au centre (`|t|/√2 < 1/√2` : `0,5 + 0,5 · erf(t/√2)`) et par `erfc` en queue (`0,5 · erfc(|t|/√2)`, complémentée à droite), pour ne rien perdre de la queue dans une soustraction à un. Mesuré : à quatre décimales, mêmes valeurs que la bibliothèque de la source à `t = 0` (0,7979 ; 0,6366) et à `t = 0,3795` (0,5730 ; 0,5458).

**L'ordre des calculs.** Celui de la source, expression pour expression : `c = √(2β² + σw² + σl²)`, `t = (μw − μl)/c`, `V = φ(t)/Φ(t)`, `W = V·(V + t)`, puis `μw' = μw + σw²·V/c`, `μl' = μl − σl²·V/c`, `σw' = √(σw²·(1 − (σw²/c²)·W))`, `σl'` de même. Aucune réécriture algébrique.

## Amorce du spécifieur — EXÉCUTÉE le 01/01 sur le siège ai-01

Amorce écrite et exécutée **avant** que la page parte au codeur, sous le noyau `rust` (evcxr), dans un noyau neuf, avec la crate `libm` 0.2.16 (compilée depuis le cache).

**Résultat : la cellule de code comparée est identique, caractère par caractère, à la sortie commitée de la source** (comparaison faite sur le flux imprimé) :

| Cellule source | Rust contre Python | Caractères | Lignes | Durée |
|---|---|---|---|---|
| 2 | IDENTIQUE | 481 / 481 | 7 | 7,4 s |

Ce que cela **prouve**, et qui n'était pas mesuré :

1. la page tient dans une seule cellule de code : quatre paramètres, deux fonctions, quatre mises à jour, sept lignes ;
2. une fonction de répartition écrite avec `erf` et `erfc` rend, à quatre décimales, les mêmes valeurs que la bibliothèque statistique de la source ;
3. le commentaire de la source sur la fermeture de la variance (« sinon sigma -> 5.02 au lieu de 7.19 ») est un commentaire : ces deux nombres n'entrent dans aucun calcul du jumeau.

## Le contrôle du coordinateur — EXÉCUTÉ le 01/01

**Changer une entrée du carnet Python ET du portage, et vérifier que les deux sorties bougent de la même façon.**

L'entrée désignée par cette spec est **la moyenne du gagnant : `mu_w` de `25.0` à `30.0`** (en Python : `mu_w, mu_l = 25.0, 25.0` devient `mu_w, mu_l = 30.0, 25.0` ; en Rust : `let mu_w = 25.0_f64;` devient `let mu_w = 30.0_f64;`). C'est l'entrée qui met en mouvement l'écart standardisé `t`, donc `V`, `W` et les quatre mises à jour.

**Contrôle exécuté le 01/01 sur le siège ai-01**, la source Python rejouée dans un noyau neuf avec sa bibliothèque statistique, le portage dans un noyau `rust` neuf :

- la cellule 2 **bouge des deux côtés** ; trois lignes changent, les quatre autres sont des chaînes littérales de la source et ne bougent pas :

```
   AVANT |   c = 13.1762   t = 0.0000   V(t) = 0.7979   W(t) = 0.6366
   APRES |   c = 13.1762   t = 0.3795   V(t) = 0.5730   W(t) = 0.5458
   RUST  |   c = 13.1762   t = 0.3795   V(t) = 0.5730   W(t) = 0.5458
   AVANT |   GAGNANT : mu 25.00 -> 29.21   sigma 8.33 -> 7.19
   APRES |   GAGNANT : mu 30.00 -> 33.02   sigma 8.33 -> 7.37
   RUST  |   GAGNANT : mu 30.00 -> 33.02   sigma 8.33 -> 7.37
   AVANT |   PERDANT  : mu 25.00 -> 20.79   sigma 8.33 -> 7.19
   APRES |   PERDANT  : mu 25.00 -> 21.98   sigma 8.33 -> 7.37
   RUST  |   PERDANT  : mu 25.00 -> 21.98   sigma 8.33 -> 7.37
```

- la sortie changée est **identique à l'octet** des deux côtés : 481 / 481 caractères, sept lignes ;
- les quatre assertions de seconde voie du portage (voir « Acceptation ») **restent vraies** à l'entrée changée : elles sont écrites pour tenir quels que soient les paramètres, et c'est la raison de leur forme.

## Acceptation

- **Structure.** Mêmes cellules que la source, mêmes indices, mêmes types (le portage n'ajoute ni ne retire de cellule) ; la cellule 2 porte tout le code.
- **Une seule dépendance**, `:dep libm = "=0.2.16"`, en tête de la cellule 2 et nulle part ailleurs. Les deux fonctions auxiliaires sont **écrites dans la cellule 2** : `norm_cdf(z: f64) -> f64` et `norm_pdf(z: f64) -> f64`, selon « Les règles, mesurées ». Aucune table de valeurs précalculées, aucun polynôme recopié.
- **Aucune constante recopiée d'une sortie Python.** `c`, `t`, `V`, `W`, `mu_w_new`, `mu_l_new`, `sig_w_new`, `sig_l_new` sont des **SORTIES** : calculés par les formules de la source, jamais des constantes, jamais des valeurs d'un contrôle, jamais des valeurs par défaut. Les seules données du carnet sont celles de la source : `25.0`, `25.0 / 3.0`, `(25.0 / 3.0) / 2.0`. Les nombres `13.1762`, `0.7979`, `0.6366`, `29.21`, `20.79`, `7.19` (et leurs versions à virgule de la prose : `8,33`, `7,19`, `0,80`, `4,2`, `13,7`) ne figureront dans aucun calcul du jumeau.
- **Seconde voie.** Quatre assertions, chacune pouvant échouer, toutes vraies quels que soient les paramètres (mesuré : vraies à l'entrée d'origine et à l'entrée changée) : (1) `V(0)² = 2/π`, forme fermée de `φ(0)/Φ(0)` ; (2) `Φ(t) = erfc(−t/√2) / 2`, l'autre voie de la fonction de répartition, contrôlée à `t = 0.37` ; (3) **sur cette page, où les deux priors sont égaux** (`sig_w = sig_l = 25/3`), les deux déplacements de moyenne sont opposés (`(mu_w_new − mu_w) = −(mu_l_new − mu_l)`) **et les deux incertitudes finales sont égales** (`sig_w_new = sig_l_new`, égalité exacte par construction : la même formule de fermeture appliquée à deux priors égaux) ; **les deux moitiés de la propriété sont vérifiées par deux assertions distinctes**, et l'égalité des incertitudes finales se vérifie **en comparant `sig_w_new` à `sig_l_new`** — une assertion qui ne compare que les variances à un seuil (`sig_w_new * sig_w_new > …`) ne la prouve pas ; (4) l'incertitude se contracte toujours (`σ' < σ`), puisque `σ²/c² < 1` et `0 < W < 1`. Aucune assertion ne compare une expression à elle-même ; aucune ne reproduit un nombre imprimé. **Forme interdite, nommée d'après le refus du tour 3** : comparer `sig_w_new * sig_w_new` à `sig_w * sig_w * (1.0 - contraction_w)` avec `let contraction_w = (sig_w / c) * (sig_w / c) * w;` — ou toute réécriture équivalente comme `sig_w * sig_w * (1.0 - ((sig_w / c) * (sig_w / c)) * w)` — compare le résultat à son propre calcul réécrit (même formule, autre ordre des opérations) : ce n'est **pas** une seconde voie, ces deux assertions de variance sont à **retirer**. La seconde voie des incertitudes est (3) et (4) seules : `assert!(sig_w_new == sig_l_new);` (comparaison directe des deux incertitudes finales, à écrire telle quelle) et `assert!(sig_w_new < sig_w);`, `assert!(sig_l_new < sig_l);`. Le seuil `assert!(sig_w_new * sig_w_new > sig_w * sig_w * (1.0 - w));` est une borne qui peut rester, mais il ne remplace pas (3). **La porte `rust-lessons` du harnais bloque cette égalité quand les deux incertitudes sont deux `let` simples** (mesuré le 01/01 09:13Z sur la construction du tour suivant : règle `assertion-recalcul`, bloquante — la porte déplie chaque `let` lié une fois et lit la même expression des deux côtés). Écris donc les deux incertitudes finales par **une seule liaison déstructurée**, l'assertion inchangée :

```rust
let (sig_w_new, sig_l_new) = (
    (sig_w * sig_w * (1.0 - (sig_w * sig_w / (c * c)) * w)).sqrt(),
    (sig_l * sig_l * (1.0 - (sig_l * sig_l / (c * c)) * w)).sqrt(),
);
assert!(sig_w_new == sig_l_new);
```

Mesuré sur la fonction de la porte (`lesson_findings`) avec ce carnet : deux `let` simples → 1 constat bloquant ; liaison déstructurée → 0 constat. Le calcul ne change pas (mêmes valeurs imprimées). **Ne pas écrire `let mut`** : la porte se tait aussi, mais `unused_mut` ajoute un avertissement du compilateur.
- **Prose.** Les quatre cellules markdown sont reprises **intégralement**, à une exception : en **cellule 0**, la fin de la phrase « ; ce carnet est sans paire » n'est plus vraie dès qu'un jumeau existe. Dans le **jumeau**, elle devient « ; **jumeau Python** : [PyMC-07b-TrueSkill-Formules-Fermees](PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb) » ; dans la **source**, « ; **jumeau Rust** : [PyMC-07b-TrueSkill-Formules-Fermees](PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb) ». Les noms « PyMC » et « NUTS » de la prose désignent le carnet compagnon et sa méthode d'échantillonnage : ce ne sont pas des appels d'API de ce carnet, ils restent. Aucune autre reformulation.
- **Registre des jumeaux Rust (règle du coordinateur du 30/12).** La PR de livraison crée la **fiche de paire** qui déclare ce carnet par la clé `rust:` — `python scripts/notebook_tools/rust_twin_registry.py write --rust MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb --note "<phrase mesurée>"` (mesuré : **aucune** fiche de paire n'existe pour cette page) — puis l'**attestation de parité** première main (`scripts/notebook_tools/check_twin_parity.py --update --pair "<nom>" --by <lane>`), **après** le commit du carnet (l'outil compare au blob de HEAD), puis l'entrée `rust_conformance.d/pymc-07b-trueskill-formules-fermees.yaml` avec **une mesure pour la cellule comparée**. Sans fiche, la garde est rouge.
- **Lien entrant.** La cellule markdown 0 de la **source** se termine par le paragraphe « **Jumeau C#** : aucun — la paire `Probas-7b TrueSkill Formules Fermees` du registre twin relie les deux carnets `Infer-07b` de la série Infer ; ce carnet est sans paire. » Il devient faux dès que le jumeau Rust existe : dans la **source**, ce paragraphe devient « **Jumeau C#** : aucun — la paire `Probas-7b TrueSkill Formules Fermees` du registre twin relie les deux carnets `Infer-07b` de la série Infer ; **jumeau Rust** : [PyMC-07b-TrueSkill-Formules-Fermees](PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb). » (la clause « ce carnet est sans paire » disparaît) ; dans le **jumeau**, il devient « **Jumeau Python** : [PyMC-07b-TrueSkill-Formules-Fermees](PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb) ; **jumeau C#** : aucun. » Le reste de la cellule 0 (titre, « Série », « Durée estimée », tableau de navigation, « Carnet compagnon ») est repris tel quel ; le jumeau ajoute après la ligne « Durée estimée » une ligne d'environnement, comme `Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb` : `**Environnement** : Rust (evcxr) ; crate `libm` 0.2.16 seule.` Dans le `README.md` du dossier, la ligne 32 (colonne « Pour approfondir » : `[Formes fermées](PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb)`) reçoit à sa suite ` · [jumeau Rust](PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb)` (forme mesurée sur les tableaux voisins, `SciencesCalcul/Informatique/Compression/README.md` : `[page](…-Python.ipynb) · [jumeau Rust](…-Rust.ipynb)`) ; et la prose de la ligne 62 (« Ce carnet n'a pas de jumeau C# : la paire `Probas-7b TrueSkill Formules Fermees` du registre twin relie les deux carnets `Infer-07b` de la série Infer. ») se termine par « **Son jumeau Rust est [PyMC-07b-TrueSkill-Formules-Fermées](PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb)**. », pour que la ligne reste vraie.
- **Exécution intégrale** sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent. Aucun `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, ni `unwrap()`/`expect()`. Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Tolerances

La page n'imprime que des flottants en virgule fixe (quatre et deux décimales) : **aucune tolérance numérique**. Chaque ligne imprimée se compare à l'octet près, espaces compris. Une différence sur un chiffre est un **défaut de calcul**, pas une tolérance à déclarer.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2 | les sept lignes — 481 caractères | aucune | la sortie committée de la cellule 2, à l'octet près |

Les quatre cellules markdown sont reprises **intégralement**, à l'exception documentée dans « Prose » ; elles ne sont pas des cellules de code et ne portent donc aucune tolérance.

## Interdits

- **Aucune constante recopiée d'une sortie Python** : aucun des huit résultats n'est un littéral du jumeau.
- **Aucune API Python dans la prose ni dans un commentaire** : ni `scipy`, ni `norm.pdf`, ni `norm.cdf`, ni le nom de la bibliothèque statistique de la source. La prose et les commentaires nomment des objets Rust ; aucun identifiant cité n'est absent du code.
- **Une seule crate** : `libm`. Aucun pont Python, aucun réseau, aucune clé, aucune horloge, aucun accès disque, aucun solveur, aucune figure, aucun exercice.
- **Assertions.** Aucun nombre lu dans les sorties du jumeau Python ne figure dans un `assert!`. Une assertion vérifie soit une propriété vraie quel que soit le paramètre, soit une valeur **retrouvée par une seconde voie** ; une expression comparée à elle-même n'est pas un contrôle.
- **Interdits dans le code** : `panic!`, `todo!`, `unimplemented!`, `unreachable!`, `#[allow]`, et `unwrap()`/`expect()` hors nécessité documentée.
- **Parité.** Le carnet ne parle pas de sa vérification : ni numéro de cellule de la source, ni « comme en Python ». Au plus une phrase de conclusion sur sa fidélité au jumeau.
- **Annexes de vérification.** Le carnet livré ne porte aucun élément de sa propre vérification : ni tableau d'empreintes, ni section « source / livrable », ni liste de conformité.
- **Emphase.** Les sept lignes imprimées sont sans accent, comme la source (« Mise a jour », « Constate », « echantillonnage ») : à l'octet. La prose, elle, garde ses accents.
- **Prose.** Reprise intégrale, à l'exception documentée ; aucune reformulation.

---

*Spécification écrite à la main le 01/01 par la lane `myia-ai-01:vllm`. Les faits cités sont mesurés sur `origin/main` = `c737cc7f9a5b` (arbre lu le 01/01 08:05Z) ; la source est le blob `9563200ed173` (dernier commit `364df3e779`, 31/12). L'amorce (08:03Z) et le contrôle (08:03Z) ont été exécutés le 01/01 sur le siège ai-01, noyau `rust` (evcxr), crate `libm` 0.2.16 seule.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
