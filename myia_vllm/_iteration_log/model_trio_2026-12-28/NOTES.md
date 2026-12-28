# Trois modèles complémentaires sur les GPU de la flotte — ce qui tient, ce que le harnais peut gagner

Lane `myia-po-2025:vllm`, 28/12/2026. Question du user : « rajouter Neutrino-2,
MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF et Loyal-Puli-1.5-30B à l'analyse de ce qui peut tenir
sur les GPU ; voir si, avec les autres modèles testés, on peut faire un harnais sk-agent
combinant 3 modèles particulièrement complémentaires, la distribution des rôles étant importante ».

Qualificateurs : **VÉRIFIÉ** = mesuré ici ou lu dans le code/le Hub ; **RAPPORTÉ** = chiffre d'un
éditeur, non rejoué par nous ; **SUPPOSÉ** = inférence à confirmer par une mesure.

---

## 1. Le matériel — la prémisse du user est à corriger

**VÉRIFIÉ** (`nvidia-smi` sur po-2025, 28/12 ~21:2xZ) : **un seul GPU** sur ce siège,
`NVIDIA GeForce RTX 3080 Ti Laptop GPU`, 16 384 MiB, SM 8.6, dont 15 154 MiB occupés par le
moteur SenseNova en service. `Win32_VideoController` ne montre qu'elle plus un Intel Iris Xe
(partagé) et un adaptateur d'affichage distant. Il n'y a **pas deux cartes de 16 Go ici**.

La carte utile de la flotte est répartie sur **trois sièges distincts** :

| siège | GPU | VÉRIFIÉ | service en cours |
|---|---|---|---|
| **po-2025** (ce siège) | 1× RTX 3080 Ti **Laptop**, 16 384 MiB | 28/12/2026 | SenseNova-Loop-9B (`:5003`), le tier mini du sk-agent et la base du convoyeur `mini_tests` |
| **po-2026** | 1× RTX 3080 Ti **Laptop**, 16 384 MiB | 06/12 et 18/12/2026 | Alpie Seed 9B Q4_K_M (essai 7 j depuis le 26/12) ; Mellum 12B AWQ avant |
| **po-2028** | 1× RTX 3070 Ti, **8 GiB** | 30/11/2026 (banc #624) | voltron-1-mini (`:5028`), étage b = frognano-4b par le hub, étage c = swift par le hub |
| ai-01 | 3× RTX 4090, 24 Go | 23/12/2026 | Muse Glimmer 1.5 30B INT4, PP=2 |

**Conséquence de conception** : les deux cartes de 16 Go sont sur **deux machines différentes**
⇒ un même modèle ne peut pas être *shardé* entre elles. Le « harnais à 3 modèles » est donc
forcément **trois services distincts sur trois sièges**, un modèle par siège — ce qui est
exactement la distribution des rôles demandée, et non un obstacle.

## 2. Ce qui tient (poids publiés, Hub, 28/12/2026)

Tailles de fichiers = poids seuls. Le KV, les tampons et le surcoût d'exécution ne sont pas
compris ; la colonne « mesuré » donne l'empreinte réelle quand elle existe.

| modèle | fichier | poids | 16 Go | 8 Go (po-2028) | moteur | licence |
|---|---|---|---|---|---|---|
| **SenseNova-Loop-9B** (service) | AWQ officiel | — | **servi** (0,90 util ⇒ ~14,7 Go) | non | vLLM | à vérifier au registre |
| **MiniCPM5-15B-A2.5B** | `openbmb/…-Q4_K_M.gguf` | **8,490 GiB** | **oui** — 10 507 MiB mesurés (llama.cpp, ctx 32K) | non | llama.cpp ≥ b12977 / vLLM (nightly du 29/11) | Apache-2.0 |
| **MiniCPM5-15B-A2.5B** | `openbmb/…-Q8_0.gguf` | 14,875 GiB | non (pas de KV) | non | idem | Apache-2.0 |
| **MiniCPM5 JuskoDynamic** (jackjusko) | Q4_K_M 8,413 · **Q3_K_M 5,867** · Q2_K 4,776 GiB | idem | oui (Q4/Q3) | **oui en Q3_K_M** | llama.cpp « MiniCPM5-capable » | Apache-2.0 |
| **Loyal-Puli-1.5-30B** | `TQ1_G` 7,081 GiB (ternaire) | 7,081 | oui **mais** NAL (§5) | limite (7,08 sur 8) | llama.cpp **+ patch Loyal** | **NAL v1.0** |
| Loyal-Puli-1.5-30B | Q4_K_M 15,772 · Q5_K_M 18,451 · Q6_K 21,297 · Q8_0 27,579 GiB | | non | non | llama.cpp | NAL v1.0 |
| **Muse-Glimmer-1.5-30B** (base) | `INT4-Q4_K.gguf` (officiel) | **14,609 GiB** | **non** (pas de place KV) | non | llama.cpp | **Apache-2.0** |
| Muse-Glimmer-1.5-30B (base) | `dflash-…Q4_K.gguf` | 1,755 GiB | (drafter, pas autonome) | | llama.cpp | Apache-2.0 |
| **Neutrino-2** | `neutrino-2-packed.gguf` (shurenberg23) | **4,871 GiB** + mmproj 0,322 + draft 0,228 | oui | **oui** (32K ctx annoncé à 8 Go) | llama.cpp (conversion tierce) | Fermion Community License 1.1 |
| Neutrino-2 (officiel) | `neutrino-2-server.weights` | 4,466 GiB | oui | oui | runtime `fermion-research` (pip) | idem + conditions runtime distinctes |

**VÉRIFIÉ côté moteur** (ce fork de vLLM, `vllm/model_executor/models/registry.py`) :
`MiniCPM5MoEForCausalLM` (ligne 157) et `MuseGlimmerForConditionalGeneration` (ligne 586) sont
**supportés nativement** ; `Inkling2LoopForConditionalGeneration` (ligne 490) l'est aussi.
En revanche **`Neutrino2` n'y est pas** : le checkpoint officiel de Neutrino-2 est en MLX
(`.weights`), pas en safetensors ni en GGUF ; il faut passer par le runtime Fermion ou par une
conversion tierce (GGUF `shurenberg23`, `paulccg`, `hirokidesuyo` — ce dernier en Q5_0 17,4 GiB,
trop gros pour nous).

**Neutrino-2 — l'écart de format est le vrai obstacle, pas la taille.** RAPPORTÉ (carte éditeur) :
26,4 Md de paramètres compressés 10,87× à 4,80 Go, 98,8 % de l'accuracy d'Inkling-2-Mini sur neuf
benchmarks, 131 072 tokens de contexte dans 6,3 Go de RAM avec Fermion-KV, ≥ 8 Go de VRAM, Turing
ou plus récent, Windows 10/11. Le draft pour la spéculation (0,128 Go) est séparé. **Rien de tout
cela n'est mesuré chez nous** ; la seule donnée locale est la taille des fichiers.

## 3. Ce qui est déjà mesuré (banc figé 91 items, `mech_bench_v3b`, profil `sense_fleet`)

| modèle | siège | score /91 | outils /15 | débit | empreinte |
|---|---|---|---|---|---|
| **MiniCPM5-15B-A2.5B** (vLLM + llama.cpp) | po-2026 | **86, 86, 86, 85** | 14, 14, 14, 13 | 149,3 tok/s simple ; 152→281 à N=8 | 10 507 MiB (llama.cpp, 32K) ; 13 836 MiB (vLLM GPTQ, KV 141 312 tok) |
| MiniCPM5 + DSpark k=7 | po-2026 | — | — | 422 tok/s à N=8 (vLLM) | KV 55 296 tok (**−61 %**) |
| **SenseNova-Loop-9B** (4 graines) | po-2025 | 82, 81, 83, 80 | 14, 13, 14, 14 | 43 / 147 / 274 tok/s (N=1/4/8) | KV 150 440 tok |
| Mellum 2.1 12B AWQ | po-2026 | 84, 83, 85, 82 | 12, 11, 11, 12 | 139,5 tok/s ; 266–273 chargé | ~14,3 Go |
| Alpie Seed 9B Q4_K_M | po-2026 (depuis le 26/12) | 33/40 (pack réel) ; Mellum 20/40 | 8/8 | 68,1 tok/s | contexte 4×8 = 192 vs 131 072 |
| Voltron-1-mini | po-2028 | 88/120 off, 110/120 on (corpus 120) | — | 92,1 tok/s | KV 159 248 tok |
| MiMo (3 graines) | po-2025 | 77, 76, 76 | 13, 12, 10 | — | — |
| Bielik | po-2025 | 72 | 9 | — | — |

**Neutrino-2, Loyal-Puli et MiniCPM5-JuskoDynamic ne sont pas dans ce tableau : ils n'ont jamais
été mesurés chez nous.** L'ajout d'un modèle « complementaire » n'est donc pas encore une
décision : c'est une mesure à faire.

## 4. Ce que le harnais peut gagner — mesuré sans aucun appel modèle (28/12/2026)

Outil : `myia_vllm/scripts/testing/bench_headroom.py` (rejoue des passes enregistrées, aucun
appel). Passes disponibles **sur ce siège** (`.tmp/bench/p-sense-fleet-s42..45.jsonl`,
`p-mimo-s43..45.jsonl`, `p1-bielik.jsonl`) ; calcul du plafond par famille et de l'union :

```
PASS sense42 82/91   sense43 81/91   sense44 83/91   sense45 80/91
PASS mimo43  77/91   mimo44  76/91   mimo45  76/91   bielik   72/91

plafond par famille (union de ses passes)   sense 88/91   mimo 86/91   bielik 72/91
plafond du pool local (sense+mimo+bielik)                    91/91
couverture : 4 items par 1 famille, 19 par 2, 68 par 3
unique sense   : c19, c23, t09
unique mimo    : (aucun)
unique bielik  : q17
sense+mimo 90/91   sense+bielik 91/91   mimo+bielik 88/91
```

**RÉSULTAT 1 — la couverture est déjà saturée.** Les trois familles testées sur ce siège
couvrent **91/91 items** : le pool déjà connu ne laisse **aucun item hors d'atteinte**. Ajouter
un modèle ne peut donc pas « couvrir plus » ; il peut seulement être **plus fort sur des items que
les autres ratent**, ou **servir de sélecteur**.

**RÉSULTAT 2 — l'étude de po-2026 (07/12) a mesuré où est le vrai goulot.**
`_iteration_log/harness_synergy_po2026/NOTES.md`, même banc, même profil :
plafond d'union MiniCPM5 + Mellum = **88–90/91** ; les sélecteurs déployables atteignent
**80/83** (routage par classeur Voltron, **3 appels de classification ≈ 61 s**) et **82/83**
(vérificateur Swift, **83 appels**) ; **le contrôle « lire le même modèle deux fois » plafonne à
79/83**, sous la barre pré-enregistrée ⇒ **relire un modèle deux fois n'est pas un second
modèle** ; l'accord octet-pour-octet est sûr (172/172 justes) mais ne couvre que 33–36 items
sur 91. Blind spot partagé : `t05` (l'item que ni MiniCPM5 ni Mellum ne passe, 10 fois sur 10).

**Conclusion de l'analyse** : le gain d'un harnais à 3 modèles vient de **la force des membres**
et **de la qualité du sélecteur**, pas du nombre de modèles ni de leur diversité prise
seulement. La règle qui marche est mesurée, et elle est economy : *un classer qui lit les réponses*
(Voltron, 3 appels) rend le même résultat que *un vérificateur qui les relit une à une*
(Swift, 83 appels). Un modèle de plus n'est utile que s'il (i) gagne des items que personne ne
gagne, ou (ii) **route** mieux que le classer actuel.

## 5. Portes de gouvernance (elles décident de la sélection, pas le débit)

- **Loyal-Puli-1.5-30B — licence NAL v1.0 (LoyalAI/Loyal-Puli-1.5-30B-GGUF, `LICENSE-NAL.txt`).**
  §11(b)(i) : *« you may not knowingly, directly or through another party integrate the Model with
  any Anthropic Product in an automated workflow, including by having one invoke the other or
  process the other's outputs »*. §11(a) : aucune permission à Anthropic. §10 : attribution
  obligatoire « Powered by … by Loyal » (une mention par flux suffit ; §10(c) pour les runs
  sans UI ni API). §11(c) : offrir le modèle **et** des produits Anthropic comme des choix
  indépendants reste permis. Notre harnais visé (Claude Code → sk-agent → sélection) tombe
  **sous (b)(i)** si le modèle-selected process la sortie d'un produit Anthropic.
  **Position recommandée** : Loyal-Puli est **écarté du service intégré** ; il reste mesurable
  comme service autonome si le propriétaire le juge conforme. La décision est celle du
  propriétaire, pas la nôtre.
- **Muse Glimmer 1.5 30B (base)** : Apache-2.0 — mais son seul GGUF officiel fait **14,609 GiB**,
  qui ne tient pas sur 16 Go avec le KV. Le **TQ1_G ternaire à 7,08 GiB n'existe que chez Loyal**
  (donc sous NAL, avec son patch llama.cpp). Passer la base Apache en ternaire supposerait que
  **nous** fassions la conversion et le port du format — décision de coût et de droit, à arbitrer
  avant toute fenêtre.
- **Neutrino-2** : poids sous **Fermion Community License 1.1** (évaluation 30 jours par
  organisation ; l'usage de service dépend du statut et des seuils ; le runtime NVIDIA et ses SDK
  ont des conditions distinctes). La GGUF tierce n'échappe ni aux poids ni à leur licence, seulement
  au runtime propriétaire.
- **MiniCPM5 et MiniCPM5-JuskoDynamic** : **Apache-2.0**, aucune porte.

## 6. Le trio proposé, et ce qu'il faut mesurer pour le valider

Rôles demandés : **producteur**, **directeur/sélecteur**, **contrôleur indépendant** — un par
siège, avec une famille différente à chaque étage (le « relire deux fois le même modèle » est
mesuré comme non-remplaçant).

| étage | siège | modèle proposé | rôle | pourquoi (mesuré) |
|---|---|---|---|---|
| **R1 · producteur qualité** | po-2026 (16 Go) | **MiniCPM5-15B-A2.5B Q4_K_M** | production large, qualité la plus mesurée | 85–86/91, outils 13–14/15, 149→281 tok/s, DSpark disponible ; vLLM natif (`MiniCPM5MoEForCausalLM`) |
| **R2 · producteur code + secours** | po-2025 (16 Go) | **SenseNova-Loop-9B** (inchangé) + **Alpie Seed 9B** en fenêtre dédiée | code, outillage, lot `mini_tests` | SenseNova : 80–83/91, 43→274 tok/s, KV 150 440, **déjà servi** ; Alpie : 33/40 réel, outils 8/8 |
| **R3 · sélecteur / routeur** | po-2028 (8 Go) | **Voltron-1-mini** (routeur, 90,1 %) | **classe** les tâches et route vers R1/R2 | mesuré : 3 appels, ≈ 61 s, 80/83 — même résultat que 83 appels de vérificateur |

**Les trois candidats du user, une fois les portes passées :**

1. **MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF** → **R3bis** : porter la qualité MiniCPM5 sur la carte
   **8 Go** en Q3_K_M (5,867 GiB), ce qui libère po-2026 pour un 30B et donne à po-2028 un
   producteur fort. VÉRIFIÉ : Apache-2.0 ; KLD auto-déclaré contre la référence BF16
   (Q4_K_M 0,0173 · Q5_K_M 0,0075 · Q6_K 0,0047 · Q3_K_M 0,0835) ; la carte dit lui-même que les
   valeurs publiques des autres quants sont **auto-rapportées sur d'autres corpus** et ne
   constituent pas un classement contrôlé ⇒ **RAPPORTÉ**, à rejouer chez nous. Attention : les
   slices `eval/` du dépôt (dev + locked) sont un corpus d'évaluation fourni par l'éditeur, à ne
   pas confondre avec notre banc.
2. **Neutrino-2** → **R2bis / contrôleur** : 26,4 Md compressés à 4,87 GiB + draft 0,228 GiB,
   donc **8 Go suffisent** et un **draft** est fourni (spéculation). Famille distincte (Inkling).
   Portes : runtime Fermion ou conversion tierce, licence 1.1, et **aucune mesure locale**.
   À noter : la spacialisation est « CLOSE 0/5 » chez nous sur vLLM (§4 de CLAUDE.md) — un draft
   GGUF sous llama.cpp serait justement le levier à retester, sur ce chemin-là.
3. **Loyal-Puli-1.5-30B** → **écarté du service intégré** (NAL §11(b)(i)), **mesurable** en
   autonome : c'est le seul candidat qui porterait une **classe 30B sur une carte de 16 Go**
   (ternaire 7,08 GiB), donc le seul à pouvoir casser les items aveugles `t05`, `c19`, `c23`,
   `q17` que les familles testées ne reprennent pas toutes. **Si le propriétaire confirme que
   l'usage intégré est exclu, ce modèle redevient le meilleur candidat R1-bis** — d'où la question
   du registre.

**Le test décisif, à coût GPU nul :** obtenir les passes de MiniCPM5 et Mellum (po-2026) et
rejouer `bench_headroom.py --mode pair` sur {SenseNova, MiniCPM5, Mellum, Alpie} — le plafond
d'union dira si l'un de ces modèles **lève** les items que les deux autres ratent. C'est ce chiffre,
et non le débit, qui décide de la composition du trio.

## 7. Plan de mesure (fenêtres, pré-enregistrements)

| # | siège | action | modèle | ce qu'on en tire |
|---|---|---|---|---|
| 0 | aucun | demander à po-2026 les passes JSONL MiniCPM5/Mellum | — | plafond d'union à 3–4 familles, sans GPU |
| 1 | po-2026 | fenêtre annoncée (Mellum/Seeds arrêtés) | MiniCPM5 JuskoDynamic Q4_K_M (8,413) et Q3_K_M (5,867 GiB) | qualité vs 85–86 de la Q4_K_M officielle ; tenue à 8 Go |
| 2 | po-2028 | fenêtre annoncée (voltron) | MiniCPM5 Q3_K_M | tenue réelle 8 Go + KV + débit ; rôle R3bis |
| 3 | po-2025 | fenêtre annoncée (SenseNova coupé) | Loyal-Puli TQ1_G — **si et seulement si** la licence est levée | seul candidat 30B sur 16 Go ; casse-t-il `t05`/`c19` ? |
| 4 | po-2025 | fenêtre annoncée | Neutrino-2 packed + mmproj + draft | 26,4 Md à 4,87 Go, contexte, gain de spéculation |

Garde-fous repris des dossiers existants : pré-enregistrement écrit, fenêtre annoncée avec
rollback, budget disque, **un seul banc lourd à la fois sur ce siège**, et les sondes de banc ne
comptent pas comme de l'adoption (#583).

## 8. Ce qui n'est pas mesuré

- Aucune mesure GPU des trois candidats ; toutes leurs caractéristiques viennent du Hub
  (poids, licence, KLD auto-déclaré) ou de la carte éditeur.
- La tenue réelle du ternaire de Loyal-Puli (7,08 Go de poids + KV + surcoût) sur une carte de
  16 Go **et** sur une de 8 Go n'est pas vérifiée ; le patch llama.cpp de Loyal n'a pas été relu.
- L'archivage du passerelle Neutrino-KV n'est pas vérifié sur SM 8.6 (annoncé Turing+, donc
  plausible) ; le surcoût du runtime `fermion-research` sur notre hôte n'est pas mesuré.
- L'union 91/91 est un **plafond d'oracle** : aucun sélecteur réel ne l'atteint (mesuré : 80–82
  sur 83 items vérifiés). Les chiffres de débit sont des mesures de banc, pas de la charge réelle
  de la flotte.
- Le trio proposé est une **hypothèse de rôles** ; la validation exige les passes du tableau §7.

## Liens

- Mandat : jsboige/vllm#583 (modèle batché réellement adopté), #628 (banc flotte + harnais
  multi-étages), #663 (pool FrogNano/Mellum/Voltron), #82 (échelle de complexité et arbre
  d'escalade).
- Étude harnais à deux modèles : `myia_vllm/_iteration_log/harness_synergy_po2026/NOTES.md`.
- MiniCPM5 sur 16 Go : `myia_vllm/_iteration_log/minicpm5_eval_po2026/NOTES.md`.
- Siege po-2026 : `myia_vllm/docs/seats/po2026-local-model.md` ; po-2028 :
  `myia_vllm/docs/seats/po2028-vllm.md`.
- Ce cycle : `myia_vllm/docs/seats/po2025-frognano.md`.
