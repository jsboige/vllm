# Assessment — `rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B`

**Date** : 2026-12-14 · **Lane** : `myia-ai-01:vllm` · **Statut** : revue sur pièces **complète**, aucune
exécution GPU, aucune fenêtre demandée.

**Objet** : trancher les questions laissées ouvertes par `NOTES.md` § « 2026-12-14 12:0xZ » —
(a) compatibilité W4A16, (b) cache de préfixe : contrainte ou prudence, (c) comptabilité KV sous fp8 —
plus la revue de code des trois fichiers du plugin.

**Provenance** : **VERIFIE** = lu dans le code de l'auteur ou mesuré dans l'image de prod
(`vllm/vllm-openai:nightly-5a571ad7f7…`, `0.35.0rc1.dev892+g5a571ad7f`) ; **RAPPORTE** = chiffre de
l'éditeur, non reproduit ; **SUPPOSE** = inférence cohérente avec le code, non mesurée.

**Corpus lu** : `README.md` (20 867 o) · `loop_sidecar.json` (763 o) ·
`vllm_looped_qwen4_exp/__init__.py` (5 400 o) · `layers.py` (33 729 o) ·
`modeling_looped_qwen4_exp.py` (57 812 o). Révision du 13/12 13:58:42Z, Apache-2.0, `library_name: vllm`,
**0 téléchargement**, 48 likes.

---

## 1. Géométrie (VERIFIE, sidecar)

| Champ | Valeur |
|---|---|
| `mode` | `gated_workspace` |
| Cœur rejoué | `core_start 12` → `core_end 28` (16 couches) |
| Passes | `num_passes 3`, `max_trained_passes 3` |
| Flux | `hc_count 4`, `hidden_size 2048` → tenseur caché **8192 canaux** |
| Rangs | `entry_rank 128`, `mixer_rank 128` |
| LoRA | `lora_rank 0`, `coda_lora_rank 0`, `lora_moe_router false` |
| Mixers | `[15, 19, 23, 27]`, `mixer_source: core_exit` |
| Divers | `per_pass_conditioning true`, `delta_rms_match true`, `loop_cd_omega 0.0` |

Sidecar = **23,9 Mo**, **11 747 328 paramètres**. Poids de base **gelés** : 0 LoRA, 0 drift, 0 Go de
poids supplémentaires — le partage est fait **par référence**.

## 2. Mécanique d'exécution (VERIFIE, code)

Trois segments par forward :

1. **Prélude** `0..11`, avec `trunk._start_layer_ple_prefetch(...)` par couche (branche PLE/engram de
   notre classe T3) ;
2. **Passe 0** du cœur `12..27` sur les `base_layers` **non modifiées** ;
3. **Passes `1..T-1`** : les couches du cœur sont rejouées sur des modules dédiés construits avec
   `prefix = "model.loop_pass_b.layers.<lid>"` (`modeling…py:874`), dont les **poids sont partagés par
   référence** avec la couche source (`share_qwen4_decoder_layer_weights`, `:306-359` — experts routés
   MoE, router, `shared_expert*`, `qkv_proj`/`o_proj`, norms, rotary, attributs GDN, indexer QSA).
   La docstring est explicite : les objets `Attention`, `QwenGatedDeltaNet` et `QSAIndexer` restent
   **distincts** (« keeping `dst_layer`'s V1 Hybrid cache objects distinct »).

Deux propriétés qui commandent tout le reste :

- **Pas de sortie anticipée de calcul.** `for p in range(1, T)` (`:1069`) va **toujours** au bout ; le
  syndrome Hyper-Connection (`VLLM_LOOPED_TAU_P1=2,536153`, `_P2=2,607781`, calculé à L27) ne sert
  qu'à choisir **par jeton**, via `torch.where` (`:1093`, `:1096`), quel état de passe alimente la tête.
  Le `T̄ ≈ 1,8-1,9` publié est donc une **statistique de sélection de sortie**, pas une économie de calcul.
- `_HC_SYNDROME_STATS` fait des `.item()` (`:1108-1109`) **sous** `if not
  torch.cuda.is_current_stream_capturing()` (`:1098`) ⇒ aucun synchronisme hôte pendant la
  capture/replay CUDA ; il en reste **un par forward eager** (préfill).

## 3. Les trois questions ouvertes

### (a) Compatibilité W4A16 — **non prouvée, et le code de l'auteur vise FP8**

- `loop_quant_ignored_layers()` (`layers.py:21`) étend temporairement `modules_to_not_convert` ; sa
  docstring cite **« `shared_expert.*` on FP8 block-quantized checkpoints at `TP > 1` »**. C'est la
  quantification que l'auteur a rencontrée et corrigée — pas le 4 bits.
- `_infer_linear_dims()` a une branche explicite sur les dtypes FP8 (`:412-428`).
- `SlicedLoRALinear` remplace les linéaires et suppose une interface de poids donnée (`weight` +
  découpe par tranches). Un linéaire **AWQ/HAWQ Marlin** expose `qweight`/`scales`/`qzeros` (ou
  `weight_packed`) : chemin **non emprunté par l'auteur**.
- Le seuil du syndrome a été calibré sur les poids FP8.

⇒ Non mesuré, **risque élevé** ; le fait que l'auteur ait traité l'exclusion FP8 prouve qu'il a vu le
problème *là*, pas qu'il l'ait vu en 4 bits.

### (b) Cache de préfixe — **contrainte structurelle, pas prudence**

- L'auteur le **prescrit** dans les deux recettes : `--no-enable-prefix-caching` (vLLM, README l.162 et
  l.174), `--disable-radix-cache` (SGLang, l.195). RAPPORTE.
- Raison (SUPPOSE, cohérente avec le code) : chaque passe écrit **son propre** KV (voir §3c) et la
  profondeur retenue varie **par jeton** ; un bloc de préfixe mis en cache par vLLM ne porte pas la
  profondeur qui l'a produit, donc sa réutilisation n'est pas sûre telle quelle.
- Conséquence chez nous : ratio de préfixe **95,6 %**, **88,7 K jetons d'invite par requête** en charge
  réelle, TTFT divisé par **×5,4** par le cache. Le désactiver n'est pas un réglage, c'est une
  régression de service.

### (c) Comptabilité KV — **le « 1× cache » n'existe pas dans le plugin vLLM**

C'est le point qui invalide la lecture optimiste du README.

- `commit_p1` n'apparaît **que** dans le README, et la ligne 183 l'attribue à l'intégration
  **SGLang** : « `sglang_looped_qwen4` … **`1x`-cache `commit_p1` snapshot/restore** over SGLang's
  `QSATokenToKVPool` and `MambaPool` ». RAPPORTE.
- Dans le plugin vLLM, les chaînes **`kv_cache`**, **`forward_context`** et
  **`kv_sharing_target_layer_name`** n'apparaissent **nulle part** (grep sur les trois fichiers).
  Or c'est ce dernier attribut qui déclenche le partage par nom côté vLLM
  (`get_shared_kv_cache_layers`, `vllm/v1/worker/gpu/attn_utils.py:160`).
- Les couches de passe ont un `Attention` distinct et `extract_layer_index("model.loop_pass_b.layers.12")`
  rend **12** : `v1/worker/utils.py:930-942` les regroupe sous le même index et appelle
  `check_runner_kv_caches_multi_layer()` — qui est un **no-op sur CUDA**
  (`vllm/platforms/cuda.py:295-296`, `pass` ; le `NotImplementedError` est le défaut d'`interface.py:1606`).
  Autorisé, et `runner_kv_caches` reçoit **un tenseur par nom de couche**.

⇒ Sur le chemin vLLM, **72 entrées de cache** (24 hors cœur ×1 + 16 cœur ×3), pas 40. À budget VRAM
constant, la capacité en jetons tombe à ≈ **40/72 = 0,56×** la nôtre, soit ≈ **0,66 M jetons** au lieu
de 1,19 M à `gpu-util 0,86`.

**Correction d'une note antérieure** (rédigée avant lecture complète) : j'avais retenu que la
plateforme CUDA lève `NotImplementedError` sur plusieurs couches partageant un index. **Faux** —
`cuda.py:295` surcharge en `pass`. Le risque n'est donc pas un échec propre au démarrage, c'est une
**allocation triple silencieuse**.

### (d) Code tiers dans l'image

- Installation `pip install -e .` + point d'entrée `vllm.general_plugins` ⇒ il faut le poser **dans
  l'image** ; ce n'est pas un checkpoint qu'on charge par chemin.
- `ModelRegistry.register_model` de `LoopedQwen4ExpForCausalLM` / `LoopedQwen4MoeForCausalLM` **et
  surcharge des architectures stock** (`Qwen4ExpForCausalLM`, `Qwen4MoeForCausalLM`, variantes
  `ConditionalGeneration`) dès que `VLLM_LOOPED_CKPT` est posé — `VLLM_LOOPED_OVERRIDE_DEFAULT_ARCH`
  vaut **1 par défaut**.
- Patche `qwen3_next.FusedMoEFactory` **globalement** le temps d'un `DecoderLayerCls(...)` (restauré en
  `finally`), et écrit des fichiers (`VLLM_LOOPED_STATS_PATH`, `VLLM_LOOPED_CAL_DUMP`).
- **0 téléchargement au hub** : aucun tiers ne l'a exercé. Notre image est une nightly `0.35.0rc1.dev892`
  alors que la cible déclarée est `v0.34.0+`.

## 4. Coût sur notre charge

| Effet | Valeur | Statut |
|---|---|---|
| Calcul (couches effectives) | 40 / 56 / 72 = **1,0 / 1,4 / 1,8** | VERIFIE (structure) |
| Latence vLLM, mode adaptatif | **×1,70-1,92** | RAPPORTE — cohérent avec 72/40 = 1,8 |
| Gain de vitesse par l'adaptatif | **nul** (le calcul va au bout) | VERIFIE |
| Capacité KV | ≈ **0,56×** la nôtre | SUPPOSE (72 entrées, §3c) |
| Cache de préfixe | **désactivé** | RAPPORTE + SUPPOSE |
| Poids supplémentaires | 0 Go (partage par référence) | VERIFIE |

Les trois premiers effets vont dans le même sens : plus lent, moins de capacité, et le levier qui
amortit notre charge (préfixe) tombe.

## 5. Ce qu'une sonde minimale testerait — *si* une fenêtre était accordée

1. Image séparée, `pip install -e .`, **`T=1` d'abord** : doit reproduire le modèle de base (canari de
   fidélité du wrapper — si `T=1` diverge, le chemin de poids est incompatible, et W4A16 est tranché).
2. `T=3` : contenu vérifié (`17×23 → 391`), latence mono et N=16, VRAM, et surtout **`GPU KV cache size`
   au boot** — s'il tombe à ≈ 0,56×, §3c est confirmé par une ligne de log.
3. W4A16 : 3 prompts de référence, `T=1` loopé contre le modèle actuel ; toute divergence = chemin de
   poids incompatible.
4. Préfixe activé : vérifier si le moteur refuse, ou sert un KV incohérent (replay).

Durée ~20-30 min, fenêtre annoncée, **sur GO**. Aucune de ces quatre étapes ne demande un GO aujourd'hui.

## 6. Verdict

**Ne pas ouvrir de fenêtre.** Ce n'est pas un jugement sur le travail de l'auteur (le sidecar est
élégant : 23,9 Mo, poids gelés, 0 drift) : c'est que le mode loopé est un **troc de raisonnement
mono-requête contre du débit agrégé, de la capacité KV et le cache de préfixe**, et que notre rôle
mesuré est l'inverse.

Les trois chiffres qui décident sont mesurés chez nous, pas chez l'auteur : **95,6 % de ratio de
préfixe**, **88,7 K jetons d'invite par requête**, **526,9 tok/s à N=16**.

**Ce qui changerait le verdict** : un usage « raisonnement difficile, une requête à la fois » (type
prover Lean), sur un **second moteur**, avec une base **FP8** et le matériel qui la porte — pas notre
prod, pas notre rôle Haiku.

**Veille** : `hf-rev-adaptive-looped` (liste fermée `qwen4_upstream_watch.json`) ; une nouvelle révision
déclenche un `WAKE`, à qualifier avant toute décision.