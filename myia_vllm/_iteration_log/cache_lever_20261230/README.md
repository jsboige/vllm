# Levier de cache du harnais (30/12 2026) — mesures et scripts

PR `jsboige-mcp-servers#2563` (`NBCODER_REVISION_ORDER=notebook_first`), ouverte 02:26:03Z,
approuvée par `MyIA-Web1` sur la tête `341ed351`, **fusionnée 02:44:29Z** (commit de fusion
`a8cf07e1edd9`). La branche épinglée du siège (`ai01-vllm/nbcoder-prod-20261217`) **ne porte pas
encore** #2563 : le basculement du pin et l'export de la variable dans le lanceur du siège sont
le geste restant.

## Ce qui est mesuré ici

| Mesure | Résultat | Script |
|---|---|---|
| Part de vue commune entre deux tours consécutifs (209 paires de tours réels du tapis) | 8,0 % (médiane 0,1 %) → **29,5 %** (médiane 25,7 %) | `measure_rounds2.py` (`measure_rounds.py` = première méthode, même état de carnet) |
| Relecture moteur entre deux tours de révision d'un même grain (SERRE-02 `#35741`, tentative 3) | **832-896 jetons relus sur ≈ 42 400-42 800** (44-56 blocs de 16) ; à l'intérieur d'une conversation, chaque appel relit tout | lu dans `live/runs/issue-35741-*/driver.log` du tapis (pas de script dédié) |
| Rétention du préfixe au moteur (4 requêtes minuscules, préfixe neuf de 7 880 jetons, 02:43-02:53Z) | +10 s → 0 jeton relu ; **+5 min → 7 808 de 7 880 (99,1 %)** ; +10 min → 7 808 | `cache_retention_probe.py` |
| Comptage des fusions de la fenêtre 24 h sur les deux dépôts du harnais | `jsboige-mcp-servers` 30 (`myia-ai-01` 30) + `jsboige/roo-extensions` 32 = **62 / 24** | `cap_count_ms.py` |
| Empreintes des clés du `.env` (aucune valeur affichée) | `VLLM_API_KEY_MEDIUM` → `sha256[:12] db2738ab1328` | `env_key_fps.py` |

**Lecture** : le moteur garde son cache ; ce qui varie d'un tour à l'autre arrive **avant** le texte
de la vue du harnais (enveloppe sk-agent : instructions d'agent, schémas d'outils). Le levier #2563
stabilise donc la partie que le harnais contrôle — utile côté fournisseur (claudish a mesuré
≈ 27 000 caractères partagés sur 270 000 chez GLM) — mais ne stabilise pas à lui seul la lecture
moteur.

## Rappel de sécurité

`env_key_fps.py` ne lit que des empreintes `sha256[:12]` ; `cache_retention_probe.py` lit la clé
dans `myia_vllm/.env` et **n'imprime que les champs d'usage**. Ne jamais ajouter une valeur de clé
en clair dans ces scripts ni dans ce dépôt (dépôt public).
