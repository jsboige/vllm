Grain: MED/notebook-rust -- lane myia-ai-01:vllm -- prev: MED/notebook-rust #35520

Trois carnets de la série ICT ont maintenant leur jumeau Rust : ICT-10-FreeEnergySurprise, ICT-15b-EnjeuBattery-Raffinement et ICT-15l-IndependanceGenerateur. Ils s'exécutent sous evcxr ; leur seule dépendance est la crate locale `myia_nb` du dépôt (une ligne `:dep` par carnet, aucune crate tierce).

| Carnet | Cellules (dont code) | Cellules de figure (SVG) | Cellules d'exercice à compléter | Valeurs comparées par la porte `rust-conformance` | Points lus par le critique |
|---|---|---|---|---|---|
| [ICT-10-FreeEnergySurprise-Rust](https://github.com/jsboige/CoursIA/blob/ai01-vllm/series-rust-8/MyIA.AI.Notebooks/IIT/ICT-Series/ICT-10-FreeEnergySurprise-Rust.ipynb) | 26 (9) | 3 | 3 | 39 | 13 |
| [ICT-15b-EnjeuBattery-Raffinement-Rust](https://github.com/jsboige/CoursIA/blob/ai01-vllm/series-rust-8/MyIA.AI.Notebooks/IIT/ICT-Series/ICT-15b-EnjeuBattery-Raffinement-Rust.ipynb) | 25 (9) | 0 | 3 | 18 | 10 |
| [ICT-15l-IndependanceGenerateur-Rust](https://github.com/jsboige/CoursIA/blob/ai01-vllm/series-rust-8/MyIA.AI.Notebooks/IIT/ICT-Series/ICT-11-Capstone-PhiFK/ICT-15l-IndependanceGenerateur-Rust.ipynb) | 25 (10) | 1 | 3 | 29 | 9 |

Les trois jumeaux sont les carnets **des branches vérifiées** ; le carnet Python ne change que par ses liens de navigation, le carnet C# ne change pas.

## Ce que le lecteur y trouve

- **Les nombres imprimés sont ceux du carnet Python.** La porte `rust-conformance` compare, sur l'arbre fusionné, la sortie de chaque cellule chiffrée avec le texte du jumeau Python : 39 valeurs pour ICT-10, 18 pour ICT-15b, 29 pour ICT-15l, 0 divergence. Le critique a relu chaque page contre sa source avant la tenue de branche : trois verdicts `approve` (29/12, 14:32Z, 14:43Z et 14:43Z).
- **Le hasard est rejoué, pas re-tiré** : les trois carnets lisent leurs tirages dans `myia_nb::nprandom::default_rng`, et ICT-15b aussi dans `myia_nb::pyrandom::PyRandom`.
- **Les exercices restent à faire** : trois cellules par carnet sont des stubs compilables (`// TODO etudiant`), sans solution ajoutée.

## Trois corrections après ma propre relecture (ICT-15b)

Le critique avait approuvé ICT-15b en notant trois remarques mineures, toutes dans du texte qui ne s'exécute pas. Elles sont corrigées ici :

1. les TODO des cellules 10 et 18 nommaient des objets Python (`N, RELAX, gs, ref` ; `do_kick(np.array([0.0]), delta)`) alors que les indices juste au-dessus nomment les objets Rust ;
2. l'énoncé de l'exercice 3 promettait un helper `restoring_step` que ce carnet ne définit pas — l'indice dit maintenant d'écrire le pas restaurateur dans la fermeture passée à `stake_index_scalar`, sur le modèle de la cellule custom A ;
3. la durée estimée de la source (20 min), retirée du jumeau, est remise.

**Aucune ligne de code ne change** : les commentaires `//` retirés, chaque cellule de code est identique à la branche vérifiée (comparaison faite par script sur les cellules 0, 10, 17 et 18, les seules touchées). Le carnet n'a **pas** été rejoué après cette correction ; l'attestation de sa paire a été refaite sur l'arbre corrigé.

## Contrôles joués sur cette branche

Sur un worktree partiel (`scripts` et `MyIA.AI.Notebooks/IIT`), sur la tête `42286953ecbb` :

| Contrôle | Résultat |
|---|---|
| `rust-conformance`, parité de paire, SHA enregistré, attestation par paire — pour les trois pages | 12 sur 12 verts |
| densité pédagogique, hiérarchie des titres, rendu des liens, forme des README, chemins cités, code commenté, repli des sorties, perte de contenu Markdown (trois carnets Python), attestations orphelines | verts |
| liens de navigation | rouge pour une raison étrangère à la PR : 6 liens vers `docs/ict/dissociations-matrix.md`, absent du worktree partiel, présent sur `main` |
| intégrité du registre des paires | 60 tests verts, 1 rouge (`test_registered_notebooks_exist_on_disk`) : des carnets de `ML/` et de `Probas/` absents du worktree partiel ; aucun de cette PR |

## Ce que je n'ai pas fait

- Je n'ai pas rejoué les trois carnets après le regroupement : ils sont ceux des branches vérifiées, et la correction d'ICT-15b porte sur du texte.
- Je n'ai pas rendu les figures SVG de cette série (3 cellules dans ICT-10, 1 dans ICT-15l) : la porte compare le texte imprimé, les dessins ne sont pas relus ici.

## Provenance

- Branches reprises : `nbcoder/auto-35257-ict-15l-independancegenerateur-rust-233c65`, `nbcoder/auto-35257-ict-15b-enjeubattery-raffinement-rust-7d2fed`, `nbcoder/auto-35258-ict-10-freeenergysurprise-rust-307935` (issues #35257 et #35258).
- Entrées `rust-conformance` ajoutées : `ict-10-freeenergysurprise`, `ict-15b-enjeubattery-raffinement`, `ict-15l-independancegenerateur`.
- Attestations de paire : `ict-14-freeenergysurprise-c` (le jumeau C# garde son numéro d'origine), `ict-19b-enjeubattery-raffinement-c`, `ict-15l-independancegenerateur-c`.

Grain: MED/notebook-rust -- lane myia-ai-01:vllm
