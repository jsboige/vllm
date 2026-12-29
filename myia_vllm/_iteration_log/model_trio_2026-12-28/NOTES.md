# Trois modèles complémentaires sur les GPU de la flotte — ce qui tient, ce que le harnais peut gagner

Lane `myia-po-2025:vllm`, 28/12/2026 ; complété le 29/12 d'après les deux revues de la PR
jsboige/vllm#1029 (cartes de po-2023, nom exact de la licence, chiffres des sélecteurs) et des
passes publiées par po-2026 (jsboige/vllm#1043). Question du user : « rajouter Neutrino-2,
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

La carte utile de la flotte est répartie sur **quatre sièges distincts** :

| siège | GPU | VÉRIFIÉ | service en cours |
|---|---|---|---|
| **po-2025** (ce siège) | 1× RTX 3080 Ti **Laptop**, 16 384 MiB | 28/12/2026 (`nvidia-smi`) | SenseNova-Loop-9B (`:5003`), le tier mini du sk-agent et la base du convoyeur `mini_tests` |
| **po-2026** | 1× RTX 3080 Ti **Laptop**, 16 384 MiB | 06/12 et 18/12/2026 | Alpie Seed 9B Q4_K_M (essai 7 j depuis le 26/12) ; Mellum 12B AWQ avant |
| **po-2028** | 1× RTX 3070 Ti, **8 GiB** | 30/11/2026 (banc #624) | voltron-1.1-mini (`:5029` au 29/12 ; `:5028` au 30/11), étage b = frognano-4b par le hub, étage c = swift par le hub |
| **po-2023** | GPU 0 = RTX 3080 Ti **16 Go** ; GPU 1 = RTX **3090, 24 Go** | fiche du siège (`myia_vllm/docs/seats/po2023-embeddings.md`, l. 17-20), lue le 29/12 — **pas mesuré par moi** | embedder Qwen3-4B AWQ sur le GPU 0 (12 883 / 16 384 MiB, relevé du siège) ; la 3090 y est notée **occupée par une autre lane** (« ne jamais y toucher ») |
| ai-01 | 3× RTX 4090, 24 Go | 23/12/2026 | Muse Glimmer 1.5 30B INT4, PP=2 |

**Il existe donc un siège de 24 Go hors ai-01** (po-2023, GPU 1), et deux phrases de ce document
en tiennent compte : « Muse Glimmer INT4 : non » (ci-dessous) ne vaut que pour **16 Go** — le
28/12, Muse a servi sur **une seule** carte de 24 Go (GPU 0 d'ai-01, 513 185 jetons de KV, sans
tier ; RAPPORTÉ par `myia-ai-01:vllm`, revue du 28/12 23:53Z) ; et Loyal-Puli n'est « le seul 30B
possible hors ai-01 » que sur **16 Go**, sa base Apache-2.0 tenant sur 24 Go (§2 et §6).
**La disponibilité de cette 3090 n'est pas établie** : la fiche du siège la donne occupée par une
autre lane ; elle est à demander à po-2023, je ne l'affirme pas.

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
| **Loyal-Puli-1.5-30B** | `TQ1_G` 7,081 GiB (ternaire) | 7,081 | **en RAM oui, sur GPU non** : le patch Loyal n'a de noyau qu'en CPU et Metal (§5) | limite (7,08 sur 8), même réserve | llama.cpp **+ patch Loyal** | **No Anthropic License v1.0 (NAL)** |
| Loyal-Puli-1.5-30B | Q4_K_M 15,772 · Q5_K_M 18,451 · Q6_K 21,297 · Q8_0 27,579 GiB | | non (Q4_K_M : pas de place KV) | non | llama.cpp courant | No Anthropic License v1.0 (NAL) |
| **Muse-Glimmer-1.5-30B** (base) | `INT4-Q4_K.gguf` (officiel) | **14,609 GiB** | **non** (pas de place KV) | non | llama.cpp | **Apache-2.0** |
| Muse-Glimmer-1.5-30B (base) | `dflash-…Q4_K.gguf` | 1,755 GiB | (drafter, pas autonome) | | llama.cpp | Apache-2.0 |
| **Neutrino-2** | `neutrino-2-packed.gguf` (shurenberg23) | **4,871 GiB** + mmproj 0,322 + draft 0,228 | oui | **oui** (32K ctx annoncé à 8 Go) | llama.cpp (conversion tierce) | Fermion Community License 1.1 |
| Neutrino-2 (officiel) | `neutrino-2-server.weights` | 4,466 GiB | oui | oui | runtime `fermion-research` (pip) | idem + conditions runtime distinctes |

**Lecture « 24 Go »** (GPU 1 de po-2023 si elle se libère, ou une 4090 d'ai-01) : par leur seul
poids, les fichiers marqués « non » pour 16 Go y tiennent — Muse-Glimmer INT4 (14,609 GiB),
MiniCPM5 Q8_0 (14,875), Loyal-Puli Q4_K_M (15,772), Q5_K_M (18,451), Q6_K (21,297, juste) — sauf
Loyal-Puli Q8_0 (27,579 GiB). C'est une **lecture de tailles de fichiers**, pas une mesure, et le
KV de 30B ne laisse pas que ça de place.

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
| Voltron-1.1-mini (finetune de LFM3-1.7B ; `voltron-1-mini` gardé en alias) | po-2028 | 88/120 off, 110/120 on (A/B du 26/11, sur 1-mini) ; **classement 82/91 = 90,1 %** (07/12, sur 1.1) | — | 92,1 tok/s (26/11, sur 1-mini) | KV 159 248 tok |
| MiMo (3 graines) | po-2025 | 77, 76, 76 | 13, 12, 10 | — | — |
| Bielik | po-2025 | 72 | 9 | — | — |

Ligne Voltron : nom servi et date dans la fiche du siège (`po2028-vllm.md`, l. 53-54, VÉRIFIÉ) ;
dates et chiffres RAPPORTÉS par `myia-po-2028:vllm` (revue du 29/12 01:13Z). Le moteur sert
`voltron-1.1-mini` depuis le 27/11 21:49:48Z.

**Neutrino-2, Loyal-Puli et MiniCPM5-JuskoDynamic ne sont pas dans ce tableau : ils n'ont jamais
été mesurés chez nous.** L'ajout d'un modèle « complémentaire » n'est donc pas encore une
décision : c'est une mesure à faire.

## 4. Ce que le harnais peut gagner — mesuré sans aucun appel modèle (28 et 29/12/2026)

Outil : `myia_vllm/scripts/testing/bench_headroom.py` (rejoue des passes enregistrées, aucun
appel ; son lecteur est repris tel quel par le calcul d'union ci-dessous : `id` présent, section
notée, `ok is True`). Passes **de ce siège** (`.tmp/bench/p-sense-fleet-s42..45.jsonl`,
`p-mimo-s43..45.jsonl`, `p1-bielik.jsonl`) ; passes **de po-2026**, publiées le 29/12 dans
jsboige/vllm#1043 (tables de verdict seules, tête `bbaee7fb4c`), sous
`_iteration_log/minicpm5_eval_po2026/passes_20261206/` :

```
PASS sense42 82/91   sense43 81/91   sense44 83/91   sense45 80/91
PASS mimo43  77/91   mimo44  76/91   mimo45  76/91   bielik   72/91
PASS (po-2026) MiniCPM5 86, 85, 86, 86    Mellum 84, 83, 85, 82

plafond par famille (union de ses passes)
   sense 88/91   mimo 86/91   bielik 72/91   MiniCPM5 89/91   Mellum 89/91
plafond du pool local (sense+mimo+bielik)                  91/91
plafond du pool complet (cinq familles)                   91/91
item pris par une seule famille (pool complet)            aucun
SenseNova + MiniCPM5        90/91   manque f08
SenseNova + Mellum          91/91
MiniCPM5 + Mellum           90/91   manque t05
SenseNova + MiniCPM5 + Mellum       91/91

réussites par passe      sense   MiniCPM5   Mellum
   f08 (fr)                0/4     0/4        1/4
   q07 (qa)                0/4     4/4        3/4
   q17 (qa)                0/4     4/4        4/4
   t05 (tools)             2/4     0/4        0/4
   c19 (code)              1/4     1/4        4/4
   c23 (code)              1/4     4/4        4/4
   f15 (fr)                4/4     4/4        0/4
score moyen                81,5    85,75      83,5
une seule passe par famille (les trois meilleures)  90/91   manque f08
```

**RÉSULTAT 1 — la couverture est déjà saturée.** Les trois familles testées sur ce siège
couvrent **91/91 items** : le pool déjà connu ne laisse **aucun item hors d'atteinte**. Ajouter
un modèle ne peut donc pas « couvrir plus » ; il peut seulement être **plus fort sur des items que
les autres ratent**, ou **servir de sélecteur**. À cinq familles, même constat : 91/91, et
**aucune famille ne possède un item qui lui soit propre**.

**RÉSULTAT 2 — l'étude de po-2026 (07/12) a mesuré où est le vrai goulot.**
`_iteration_log/harness_synergy_po2026/NOTES.md`, même banc, même profil, chiffres relus à la
source :

- plafond d'union MiniCPM5 + Mellum = **88 à 90/91** selon les passes prises (90/91 en unissant
  les huit passes publiées) ; **82/83 est le plafond sur les 83 items vérifiés — et c'est le
  score de Swift seul** (83 appels, 25,7 min, un seul raté : `t05`) ;
- **les deux sélecteurs déployables sont à 80/83 chacun** : le *montage du vérificateur* (les
  deux producteurs, Swift choisit entre leurs réponses : **83 appels, 49,9 min**, ratés `c27`,
  `f08`, `t05`) et le *routage par classe* (Voltron lit la classe **dans le texte de la tâche** :
  **3 appels de classement, 60,8 s**, ratés `f08`, `f09`, `t05`). Même score, ratés différents :
  les deux ne sont pas interchangeables ; le montage lit les réponses, le routeur lit la tâche ;
- **le contrôle « lire le même modèle deux fois » plafonne à 79/83**, sous la barre
  pré-enregistrée de 82/83 ⇒ **relire un modèle deux fois n'est pas un second modèle** ;
- l'accord octet-pour-octet est sûr (172/172 justes) mais ne couvre que 33–36 items sur 91 ;
- angle mort partagé : `t05` (la réponse est dans la question, l'outil ne doit pas être appelé),
  raté par MiniCPM5 et Mellum sur les dix passes de l'étude.

**RÉSULTAT 3 (29/12, passes de po-2026 publiées) — ce qu'un troisième producteur apporte
vraiment.** Recalcul à cinq familles, sans GPU :

- **SenseNova lève l'angle mort de la paire de po-2026** : `t05` est raté par MiniCPM5 et Mellum
  0/4 chacun, et passé par SenseNova 2/4. C'est le seul item du banc que SenseNova prend et que
  la paire ne prend pas.
- **Mellum est le complément le plus utile de SenseNova** (91/91, contre 90/91 pour MiniCPM5) :
  il reprend `f08`, `q07` et `q17`, que SenseNova rate 0/4. MiniCPM5 ne reprend que `q07` et `q17`.
- `f08` est l'item le plus dur pour ces trois familles : **1 réussite sur 12 passes** (Mellum,
  une fois). Une seule passe par famille, même en prenant les trois meilleures, laisse `f08` de
  côté : 90/91.
- **Exclusivités, parmi ces trois familles** : `t05` n'appartient qu'à SenseNova, `f08` qu'à
  Mellum, et MiniCPM5 **ne possède aucun item en propre**. Sur les cinq familles du pool, en
  revanche, aucune n'a d'item en propre.
- Ces unions sont des **plafonds d'oracle** : elles disent ce qu'un sélecteur parfait pourrait
  atteindre, pas ce qu'un harnais réel obtient (RÉSULTAT 2 : 80/83 déployés).

**Conclusion de l'analyse** : le gain d'un harnais à 3 modèles vient de **la force des membres**
et **de la qualité du sélecteur**, pas du nombre de modèles ni de leur diversité prise
seulement. Deux règles mesurées se valent sur ce banc : *un classeur qui lit la **tâche***
(Voltron, 3 appels) et *un vérificateur qui relit les **réponses** une à une* (Swift, 83 appels)
donnent le même score, 80/83, avec des ratés différents. Un modèle de plus n'est utile que s'il
(i) gagne des items que les autres ratent régulièrement, ou (ii) **route** mieux que le classeur
actuel. Au RÉSULTAT 3, (i) vaut pour SenseNova sur `t05` ; pour Mellum sur `f08`, c'est une fois
sur quatre.

## 5. Portes de gouvernance (elles décident de la sélection, pas le débit)

- **Loyal-Puli-1.5-30B — licence « No Anthropic License v1.0 (NAL) ».** C'est le titre du
  fichier lui-même (`LICENSE-NAL.txt` du dépôt `LoyalAI/Loyal-Puli-1.5-30B-GGUF` ; la carte
  porte `license_name: no-anthropic-license-v1.0`). VÉRIFIÉ le 29/12, texte lu : elle couvre
  **les modifications de poids de Loyal** ; la base, Muse Glimmer 1.5 30B de Meta, reste sous
  Apache-2.0 (le fichier `LICENSE` du même dépôt en est le texte) — Loyal-Puli est une
  reconstruction ternaire de Muse Glimmer.
  §11(b)(i) : *« you may not knowingly, directly or through another party integrate the Model
  with any Anthropic Product in an automated workflow, including by having one invoke the other
  or process the other's outputs »*. §11(a) : aucune permission à Anthropic. §10 : attribution
  obligatoire « Powered by [Model Name] by Loyal » (une mention par flux suffit ; §10(c) pour
  les runs sans UI ni API). §11(c) : offrir le modèle **et** des produits Anthropic comme des
  choix indépendants reste permis. Notre harnais visé (Claude Code → sk-agent → sélection) tombe
  **sous (b)(i)** si le modèle sélectionné traite la sortie d'un produit Anthropic. **Même une
  mesure lancée depuis cette session** (un produit Anthropic qui invoque le modèle et lit sa
  sortie) est de cette forme : rien n'est lancé avant la réponse du propriétaire.
  **Position recommandée** : Loyal-Puli est **écarté du service intégré** ; il ne reste mesurable
  en autonome que si le propriétaire le juge conforme. La décision est celle du propriétaire, pas
  la nôtre (question `Q-LICENSE-PULI` au registre `global`).
- **Loyal-Puli — second motif, technique et indépendant de la licence (VÉRIFIÉ le 29/12).** Le
  fichier ternaire `TQ1_G` (7,081 GiB) ne se lit qu'avec le patch llama.cpp de Loyal
  (`llama.cpp-puli-tq1g.patch`, 78 685 octets, lu) et **ce patch ne contient aucune occurrence
  de « cuda »** : il n'ajoute que des noyaux CPU (produit scalaire AVX2 et générique) et Metal.
  La carte dit de même : *« It adds the TQ1_G type with CPU and Apple Metal kernels »*, et donne
  10 jetons/s sur 32 cœurs x86 (RAPPORTÉ). Sur nos cartes NVIDIA, les multiplications ternaires
  s'exécuteraient donc sur le **processeur** (SUPPOSÉ d'après le contenu du patch ; la vitesse sur
  nos hôtes n'est pas mesurée). Les quatre autres fichiers (Q4_K_M 15,77 GiB et plus) tournent
  sur un llama.cpp courant, mais ne tiennent pas sur 16 Go avec le KV. **Sur notre matériel,
  Loyal-Puli n'a donc aucun avantage sur sa propre base** : Muse Glimmer, Apache-2.0, est le 30B
  à retenir hors 16 Go — et ai-01 le sert déjà.
- **Muse Glimmer 1.5 30B (base)** : Apache-2.0 — son seul GGUF officiel fait **14,609 GiB**,
  qui ne tient pas sur 16 Go avec le KV mais tient sur 24 Go (le 28/12, sur une seule carte de
  24 Go, RAPPORTÉ par ai-01). Le **TQ1_G ternaire à 7,08 GiB n'existe que chez Loyal** (donc
  sous NAL, avec son patch llama.cpp sans noyau CUDA). Passer la base Apache en ternaire
  supposerait que **nous** fassions la conversion **et** le port d'un noyau CUDA — décision de
  coût et de droit, à arbitrer avant toute fenêtre.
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
| **R3 · routeur** | po-2028 (8 Go) | **Voltron-1.1-mini** (routeur ; 90,1 % de classes justes) | **classe la tâche** et route vers R1/R2 | mesuré : 3 appels, 60,8 s, 80/83 — même score que 83 appels du vérificateur, ratés différents. **Routeur seulement** : « vérificateur » n'a pas été mesuré pour Voltron |

**Variante R1** : Mellum 2.1 12B AWQ (po-2026 ; 84, 83, 85, 82 sur 91). Son union avec SenseNova
est 91/91, contre 90/91 pour MiniCPM5 (RÉSULTAT 3). L'écart tient à **un seul item**, `f08`,
que Mellum ne passe qu'une fois sur quatre : c'est un plafond d'oracle, il ne tranche pas entre
les deux. MiniCPM5 reste proposé en R1 comme membre le plus fort (score moyen 85,75 contre 83,5)
et natif dans vLLM.

R3 est accepté comme routeur par son siège (`myia-po-2028:vllm`, 29/12 01:13Z). **Mais il
n'est pas appelable depuis sk-agent sur po-2028 aujourd'hui** (mesuré par son siège, 29/12
00:45–01:05Z) : le gabarit `sk_agent_config.template.json` déclare le modèle `voltron-harness`
et quatre presets (`voltron-extract`, `-classify`, `-numbers`, `-diff`), mais le sk-agent servi y
liste 58 agents et **aucun** preset `voltron-*`. Demande ouverte :
jsboige/jsboige-mcp-servers#2527. Les mesures de routage du §4 ont toutes été faites sur la paire
MiniCPM5 + Mellum : **le routage sur ce trio-ci n'est pas mesuré.**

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
   À noter : la spéculation est « CLOSE 0/5 » chez nous sur vLLM (§4 de CLAUDE.md) — un draft
   GGUF sous llama.cpp serait justement le levier à retester, sur ce chemin-là.
3. **Loyal-Puli-1.5-30B** → **écarté du service intégré**, pour deux motifs indépendants (§5) :
   la licence « No Anthropic License v1.0 (NAL) », §11(b)(i), et l'absence de noyau CUDA pour
   son fichier ternaire. Sa « classe 30B sur 16 Go » (TQ1_G, 7,08 GiB) tient **en mémoire vive,
   pas sur le GPU** : sur nos cartes NVIDIA, il tournerait sur le processeur (SUPPOSÉ d'après le
   patch). L'argument « casser les items aveugles » ne tient plus depuis le RÉSULTAT 3 : les
   items que les familles testées ratent sont déjà repris par l'une d'elles — `t05` par SenseNova
   (2/4), `c19` par Mellum (4/4), `c23` par MiniCPM5 et Mellum (4/4), `q17` par MiniCPM5 et
   Mellum (4/4). **Aucune fenêtre GPU n'est à
   ouvrir pour ce modèle** ; il ne redevient un candidat que si le propriétaire juge l'usage
   conforme **et** si un noyau CUDA existe — d'où la question `Q-LICENSE-PULI` au registre.

**Le test décisif, à coût GPU nul — fait le 29/12.** Les passes de MiniCPM5 et Mellum ont été
publiées par po-2026 (jsboige/vllm#1043) et l'union à cinq familles recalculée (RÉSULTAT 3).
Elle dit lequel de nos modèles **lève** l'item que la paire de po-2026 rate : SenseNova, sur
`t05`, et lui seul. Alpie Seed n'a pas de passage publié sur le banc de 91 (33/40 le 26/12 sur un
pack réel d'un autre format, RAPPORTÉ par po-2026 ; un passage est pré-enregistré dans #1043).
Le trio du tableau n'a **pas encore tourné ensemble** : ce qui reste à mesurer est le routage sur
ce trio (§7).

## 7. Plan de mesure (fenêtres, pré-enregistrements)

| # | siège | action | modèle | ce qu'on en tire |
|---|---|---|---|---|
| 0 | aucun | ~~demander à po-2026 les passes JSONL MiniCPM5/Mellum~~ | — | **fait le 29/12** : passes publiées dans jsboige/vllm#1043, union à cinq familles recalculée (§4, RÉSULTAT 3) |
| 1 | po-2026 | fenêtre annoncée (Mellum/Seeds arrêtés) | MiniCPM5 JuskoDynamic Q4_K_M (8,413) et Q3_K_M (5,867 GiB) | qualité vs 85–86 de la Q4_K_M officielle ; tenue à 8 Go |
| 2 | po-2028 | fenêtre annoncée (voltron) | MiniCPM5 Q3_K_M | tenue réelle 8 Go + KV + débit ; rôle R3bis |
| 3 | po-2025 | **fenêtre GPU annulée** : le TQ1_G n'a pas de noyau CUDA (§5) et sa licence est en question au registre | Loyal-Puli TQ1_G | aucune fenêtre à ouvrir ; ne redevient un candidat que si le propriétaire répond `Q-LICENSE-PULI` **et** qu'un noyau CUDA existe |
| 4 | po-2025 | fenêtre annoncée | Neutrino-2 packed + mmproj + draft | 26,4 Md à 4,87 Go, contexte, gain de spéculation |
| 5 | les trois sièges | fenêtre annoncée, pré-enregistrement écrit | **routage du trio** (R1 MiniCPM5, R2 SenseNova, R3 Voltron) sur le banc de 91 | la seule mesure qui manque pour valider la composition : 80/83 est mesuré sur la paire MiniCPM5 + Mellum, pas sur ce trio |

Une question ouverte à po-2023, sans incidence sur le trio : la disponibilité de sa RTX 3090
(24 Go), notée occupée par une autre lane — c'est là que le 30B Apache-2.0 (Muse Glimmer) tiendrait.

Garde-fous repris des dossiers existants : pré-enregistrement écrit, fenêtre annoncée avec
rollback, budget disque, **un seul banc lourd à la fois sur ce siège**, et les sondes de banc ne
comptent pas comme de l'adoption (#583).

## 8. Ce qui n'est pas mesuré

- Aucune mesure GPU des trois candidats ; toutes leurs caractéristiques viennent du Hub
  (poids, licence, KLD auto-déclaré) ou de la carte éditeur.
- **Loyal-Puli** : le patch a été lu (29/12 : aucun noyau CUDA), mais **rien n'a été exécuté**.
  Que le ternaire s'exécute sur processeur dans un llama.cpp patché, et à quelle vitesse sur nos
  hôtes, est SUPPOSÉ d'après le contenu du patch. La tenue des quatre fichiers standards
  (Q4_K_M et plus) sur 24 Go n'est pas mesurée non plus.
- **Neutrino-2** : la passerelle Neutrino-KV n'est pas vérifiée sur SM 8.6 (annoncé Turing+, donc
  plausible) ; le surcoût du runtime `fermion-research` sur notre hôte n'est pas mesuré.
- **po-2023** : je n'ai rien mesuré sur ce siège ; sa 3090 est décrite par sa propre fiche, et sa
  disponibilité n'est pas établie.
- L'union 91/91 est un **plafond d'oracle** : aucun sélecteur réel ne l'atteint (mesuré, sur la
  paire MiniCPM5 + Mellum : 80/83 pour les deux sélecteurs déployables, 82/83 pour Swift seul,
  sur les 83 items vérifiés). Les chiffres de débit sont des mesures de banc, pas de la charge
  réelle de la flotte.
- Le trio proposé est une **hypothèse de rôles** : le routage sur ce trio n'est pas mesuré (§7,
  ligne 5), et R3 n'est pas appelable depuis sk-agent sur po-2028 aujourd'hui.

## Liens

- Mandat : jsboige/vllm#583 (modèle batché réellement adopté), #628 (banc flotte + harnais
  multi-étages), #663 (pool FrogNano/Mellum/Voltron), #82 (échelle de complexité et arbre
  d'escalade).
- Étude harnais à deux modèles : `myia_vllm/_iteration_log/harness_synergy_po2026/NOTES.md`.
- MiniCPM5 sur 16 Go : `myia_vllm/_iteration_log/minicpm5_eval_po2026/NOTES.md` ; passes
  publiées : jsboige/vllm#1043.
- Sièges : po-2026 `myia_vllm/docs/seats/po2026-local-model.md` ; po-2028
  `myia_vllm/docs/seats/po2028-vllm.md` ; po-2023 `myia_vllm/docs/seats/po2023-embeddings.md`.
- Ce cycle : `myia_vllm/docs/seats/po2025-frognano.md`.
