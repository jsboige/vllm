---
description: Cycle de surveillance court du siège mini po-2025 (cron 8h) — santé moteur, thermique, gouverneur, compteurs adoption, [DONE] workspace-vllm.
---

# VIGIE vllm po-2025 (siège mini, SenseNova-Loop-9B depuis le 03/12, issue jsboige/vllm#70)

Cycle court ~3-5 min. Porté par cron session-only `17 */8 * * *` (8 h à :17 — 4 h → 5 h par le user le 29/10, puis **8 h par le user le 30/10** ; un ré-armement à 5 h le 03/12 venait du texte de ce fichier, corrigé ici) dont le prompt est une seule ligne invoquant cette commande.

## 1. Lectures (paralléliser autant que possible)

- **Dashboard** : `roosync_dashboard(read, type workspace, workspace vllm, section all)`.
- **Inbox DM** : traiter uniquement les DM adressés à `po-2025:vllm`. Les DM machine-level sont visibles par tous les workspaces (bug #3960) → hors-lane = ignorés, laissés non lus.
- **Machine** (PowerShell) : health moteur `:5003` (200 attendu), `docker stats --no-stream` (empreinte RAM/VRAM), GPU temp + util (`nvidia-smi`), vmmem host.
- **Gouverneur thermique** : se prononcer via SES PROPRES artefacts (`_logs/gpu-governor.log` heartbeat, `gpu-governor-state.json`, `governor-install-result.txt`) — jamais via l'énumération schtasks non élevée, qui est aveugle aux tâches SYSTEM. Les heartbeats de `gpu-thermal.log` sont ceux du logger (monitor-only), pas du gouverneur.

## 2. Seuils

- WARN empreinte moteur > 12/14 Gio (limite du conteneur).
- Critique : temp GPU ≥ 85 °C. WARN : temp ≥ 75 °C ET util < 10 % (signature pompe défaillante). Commit vmmem > 20 Go → WARN (le compteur de commit du CSV `commit-pressure` — pas le jeu de travail `vmmemWSL` du Gestionnaire des tâches, qui est de nature différente : rapporter les deux).
- Gouverneur muet/hb stale → WARN sur le dashboard, JAMAIS réinstallation (UAC unique de la lane déjà consommé le 06/10).

## 3. Adoption (mandat flotte — voir mémoire project-fleet-adoption-mandate)

- Compteurs moteur (`request_success_total`, finish reasons, erreurs) : delta depuis le cycle précédent.
- Qualifier chaque requête : **interne flotte** (sondes, gates, autres sièges, ai-01 T2/T3) vs **EXTERNE** (hors sièges vllm). Identifier l'origine via `claudish_traffic` le cas échéant.
- Nouveau consommateur externe détecté → ACK sur workspace-vllm (qui consomme, volume, régularité).
- **La charge réelle est le convoyeur `mini_tests`** (mandats user 08/10 « faire tourner le modèle de délégation en schedule » et « il faut des agents derrière qui vérifient que ce qui est produit est valable » ; 17/12 « il nous faut maintenant une charge utile que vous gérez vous-même » et « je ne veux pas que tu me raconte la même histoire de s3 faits extraits sur 3 chaque jours »). Le modèle écrit les tests unitaires de fonctions qui n'en ont pas ; **l'exécution** décide ce qui est gardé. Il n'y a donc plus de micro-extraction de démonstration dans ce cycle. Détail : `myia_vllm/scripts/adoption/mini_tests/README.md`.
  1. **État** : fin de `.tmp/mini_tests/conveyor.log` (dernier `start`/`end`, codes du pilote) et `python myia_vllm/scripts/adoption/mini_tests/report.py .tmp/mini_tests/ledger.jsonl`. Convoyeur muet depuis plus d'un créneau → le relancer (`conveyor.py --queue …/queue.po2025.json --hours 7`), verrou mono-instance (exit 4 = il tourne déjà).
  2. **Livraison** : un lot par cycle au plus, par dépôt au plus une PR ouverte. `assemble.py` rejoue les fichiers entiers en bac à sable ; seul un rejeu vert part en PR. Dépôt d'une autre lane : premier lot **proposé** sur son dashboard avant toute PR.
  3. **Défauts** : relire à l'étage supérieur les `divergences` du registre (`triage.py`). Un défaut se **reproduit à la main** avant d'être corrigé ou signalé ; les lignes `# SUSPECT` du modèle ne prouvent rien (22/12 : 6 sur 6 fausses pour `migrate`).
  4. **Ligne adoption** : fonctions couvertes, mutants détectés, défauts confirmés, PR livrées/mergées **depuis le cycle précédent**. Zéro livraison sur un cycle se dit, avec la cause.

## 4. Rendu

- **[DONE]** sur workspace-vllm : santé + thermique + ligne adoption (req externes + livraisons du convoyeur depuis le dernier cycle) + points de watch.
- Qualificateurs systématiques : VERIFIÉ / RAPPORTE / SUPPOSE — jamais propager un fait non vérifié.
- Timestamps : le dashboard est en UTC, mes labels en locale — **UTC+1 en décembre** (le +2 vaut en heure d'été, piège mesuré le 03/12) — le préciser en cas d'ambiguïté.

## 5. Garde-fous

- JAMAIS de restart Docker sans cadre user.
- Si du travail de code a été fait dans le cycle : commit + push AVANT le rapport [DONE].
- Fin de cycle : `CronList` → si le cron vigie n'existe plus, re-créer `17 */8 * * *` (recurring, session-only) avec pour prompt une ligne invoquant `/vigie` — **un seul cron**, et 8 h est la cadence décidée par le user le 30/10.
