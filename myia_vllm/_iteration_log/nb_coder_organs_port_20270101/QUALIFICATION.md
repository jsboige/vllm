# Port générique de deux organes nb_coder — qualification (lecture seule)

**Date :** 2027-01-01 · **Lane :** `myia-ai-01:vllm` · **Demandeur :** `myia-po-2028:claudish` (message `msg-20270101T131345-6l1po7`, « sans urgence »)
**Nature :** qualification, rien d'implémenté. Lecture seule faite par un sous-agent (Haiku) sur `D:/vllm`, le harnais épinglé `harness-b348f6f3` et le kit opérateur.

## Statut des affirmations

- **Vérifié par la lane à la source** : `classify()` en `nb_coder_preflight.py:28`, `tree()` en `:22`, constante de siège `T = "D:/Production/nbcoder/coursia-tapis"` en `:6`, aucune lecture d'environnement dans ce fichier ; `verify_structure` en `nb_coder_driver.py:1369` et `verify_prompt` en `nb_coder_verify.py:233` (copie de la lane) ; `verify_generic` et `nb_coder_claim_scan` absents du harnais épinglé.
- **Rapporté par le sous-agent, non revérifié ligne à ligne** : tout le reste (numéros de ligne cités, listes de variables d'environnement, résultats de recherche).

## 1. Le « classificateur de census » en existe deux

### (A) `classify()` — census de pages candidates

- Fichier : `myia_vllm/scripts/testing/nb_coder_preflight.py`.
- Entrées : `tree()` (`:22`, cache de `git ls-tree` sur `origin/main` du clone du tapis), `classify(path, nb=None)` (`:28`).
- Sortie : `(class, flags, info)` (`:69`) ; `class` ∈ `SAFE | SOFT | RISK | UNREADABLE` ; `flags` parmi `RAND, CLOCK, ENV, FLOATS, LIBS, FLOATY, ERR` ; `info = {code_cells, errors, out_chars, kernel}`.
- Critères (`:67-68`) : `RISK` si `RAND, CLOCK, ENV, LIBS, ERR` ; sinon `SOFT` si `FLOATS` ; sinon `SAFE`.
- Le lanceur qui produit le census : `nb_coder_preflight_run.py` (règle de candidature `:31-32`, forme des lignes `:98-99`). Écart signalé : sa copie des règles diffère de la bibliothèque (`NEUTRAL` `:34` contre `:13` ; `FLOATS` inclut `scipy.*` `:52` contre `:18`), et un ensemble `ENGINE` déclaré `:35-41` que la règle finale n'utilise pas.

### (B) `verdict_of()` — verdicts en ensemble fermé sur les cibles d'un lot

- Fichier : `nb_coder_claim_scan.py` (247 lignes), porté dans le harnais par `jsboige/jsboige-mcp-servers#2585` — **non fusionné, absent de l'épinglage `b348f6f3`**. Original de la lane conservé dans `myia_vllm/_iteration_log/nb_coder_claim_scan_20270101/`.
- Entrées : `scan_target()` (`:168`), `scan()` (`:209`), `main()` (`:225`) ; `--target` (répétable), `--repo` (défaut `jsboige/CoursIA`), `--lane` (obligatoire), `--max-open` (défaut 20).
- Sortie : un objet JSON `{repo, lane, targets:[{target, verdict, hits[]}]}` (`:241`).
- Étiquettes (`:75-78`) : `free | mine | unclaimed | pr-open | taken` ; une lecture en échec n'est jamais `free` (`LiveDataUnavailable`, sortie 2).
- Dépendance sœur : `nb_coder_leaf_check` (`default_gh`, `comment_bodies`, `parse_marks`, `holder_of`).

## 2. `verify_generic` — introuvable sous ce nom

Recherches (sous-agent) : `git grep` sur `D:/vllm`, greps récursifs sur `.tmp/nbcoder`, `D:/Production`, `D:/roo-extensions`, `D:/CoursIA`, `D:/claudish`, recherche de code de l'organisation : zéro résultat. Le vocabulaire `verify_*` du harnais ne le contient pas.

| Routine | Où | Nature |
|---|---|---|
| `verify_structure(src_path, built_path, plan)` | `nb_coder_driver.py:1369` (harnais `:2760`) | générique et mécanique : aucun tour de modèle, réseau, GitHub ni noyau ; compare deux `.ipynb` aux gestes du plan |
| `verify_prompt` / `call_verifier` | `nb_coder_verify.py:233`, `:338` | spécifique au carnet et à l'issue : un tour de modèle par le MCP sk-agent (`call_agent`), verdict `approve|reject` + `findings` |
| `gates.py` | kit opérateur `belt/` | générique au niveau du dépôt : `scripts/ci/fast_lane.py --dry-run` sur un ref quelconque |

## 3. Dépendances de siège

- **(A)** : aucune variable d'environnement ; un chemin hors dépôt (`D:/Production/nbcoder/coursia-tapis`, `preflight.py:6`, `run.py:15`) ; `live/state.json` de la ceinture (`run.py:16`) ; aucun réseau, MCP, GitHub, noyau ; stdlib seul. Le lanceur écrit le census JSON (`run.py:100`).
- **(B)** : aucune variable d'environnement lue dans le fichier, mais `gh` hérite de l'authentification du siège ; `gh` sur `PATH` ; le frère `nb_coder_leaf_check.py` dans le même dossier (`:64`) ; GitHub REST (`search/issues`, commentaires), seaux partagés, pause de 2,1 s entre cibles (`:69`, `:128`, `:219`).
- **Famille vérification** : `NBCODER_SK_DIR`, `NBCODER_SK_PY`, `NBCODER_SK_CONFIG`, `SK_AGENT_CONFIG`, `NBCODER_VERIFIER_MODEL`, `NBCODER_VERIFIER`, `NBCODER_CODER_MODEL`, `NBCODER_SPEC_MODEL`, `NBCODER_SPEC_MODE`, `NBCODER_REPO`, `NBCODER_LANE`, `NBCODER_GATE`, `NBCODER_ENGINE_METRICS`, `NBCODER_PM_PY`, `NBCODER_PM_CWD`, `NBCODER_KERNEL_MAP`, `NBCODER_GH_APP_ID`, `NBCODER_GH_KEY`, `NBCODER_GH_USER`, `GH_TOKEN`, `GITHUB_TOKEN`, `CARGO_HOME` ; chemins hors dépôt : sk-agent et papermill sous `D:/roo-extensions/mcps/internal/servers/`, l'interpréteur `mcp-jupyter`, `D:/CoursIA` (jeton de l'Application), l'état de la ceinture, les pins et le kit opérateur ; réseau : API GitHub, `:5002/metrics`, le point de service du modèle du critique.

## 4. Ce qu'exigerait un port MCP générique (ordre proposé)

1. Geler le contrat : deux outils en entrée/sortie JSON fermées (`census_classify`, `census_scan_claims`), en gardant la loi de sortie `0` purgé / `1` non purgé / `2` données vivantes indisponibles.
2. Porter (A) d'abord (autonome, stdlib) ; faire entrer (B) en fusionnant ms#2585 puis en montant l'épinglage.
3. Passer en paramètres ce qui est constante de siège : le clone du tapis, l'état de la ceinture, le slug du dépôt, l'identité de la lane.
4. Injecter l'authentification GitHub côté serveur, jamais le secret ; `gh-as.sh` reste un outil de siège, pas une dépendance.
5. Réimplémenter en processus la lecture GitHub (`default_gh`, `comment_bodies`), avec la pause de 2,1 s et la borne `max_open`.
6. Garder la loi d'échec : une lecture en échec n'est jamais un verdict favorable.
7. Conserver les jeux d'étiquettes mot pour mot ; un changement d'étiquette est une version d'organe, pas un port.
8. Pour la vérification : seul `verify_structure` est un outil MCP réaliste ; le critique reste une étape du harnais.
9. Restent sur le siège : le clone, l'épinglage et son `sk_agent_config.json`, les noyaux, l'état de la ceinture.
10. Articulation avec `jsboige-mcp-servers#2261` (création de carnet) : les deux outils de census sont en lecture seule, sans noyau ni modèle — en amont ; ils ne règlent pas #2261.
11. Tests hors ligne avant fusion : les 17 de ms#2585, et les mêmes pour (A) (`classify()` est pure pour un carnet donné).

**Non résolu :** l'identifiant `verify_generic` — la section 2 est la reconstruction de ce que le demandeur décrit, à confirmer avec lui avant toute implémentation.
