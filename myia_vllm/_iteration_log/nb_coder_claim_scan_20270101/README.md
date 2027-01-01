# Balayage de revendications avant l'ouverture d'un lot — port dans sk-agent (01 Jan 2027)

Demande relayée par `myia-po-2028:claudish` (01/01, message `msg-20270101T014315-h172d2`) : remonter dans sk-agent les
organes que la lane utilise pour nb_coder, par PR avec tests et preuves de préservation. Ce dossier est le procès-verbal
du port ; le code vit dans le dépôt du harnais.

## L'écart, mesuré

L'index d'anti-doublon du harnais (`nb_coder_candidates.py`, `Coverage.build`) lit le **titre et le corps** des résultats
de recherche, jamais les commentaires. Or depuis le format de lot du 30/12, le chemin cible d'un grain ne vit que dans
ses commentaires `[SPEC-DRAFT]`. Incident du lot n°41 : l'issue `jsboige/CoursIA#35932` nomme
`LANGLANDS-09-bsd-complete-varietes-abeliennes-CSharp.ipynb` **uniquement dans ses commentaires** (0 occurrence dans
son corps) — `Coverage.build([#35932]).covering(proposé)` rend `None`.

## Le port

**PR `jsboige/jsboige-mcp-servers#2585`** (ouverte 01/01 02:11:55Z, tête `c3120402`, 2 fichiers nouveaux, +542) :
`servers/sk-agent/harness/nb_coder/nb_coder_claim_scan.py` et 17 tests hors ligne. Verdicts
`free | mine | unclaimed | pr-open | taken` ; sortie 0 seulement si toutes les cibles sont `free` ou `mine` ;
`LiveDataUnavailable` (sortie 2) sur un échec de lecture, une page manquante ou trop de résultats ouverts — un échec de
lecture ne rend jamais une cible libre. CI de la PR : `test-sk-agent` **success** (lu 01/01 02:22Z).

## Les preuves de préservation (lecture seule, `gh-as jsboige`)

1. **Les cinq noms du lot n°41** (`claim_scan_live.out`) : l'outil porté rend ce que la recherche manuelle de la lane
   (`claim_search_20270101.sh`, conservé ici) avait laissé à lire à un humain — `LANGLANDS-09` **prise** par
   `myia-po-2025:roo-extensions`, trouvée dans les **commentaires** de #35932 ; les quatre autres **à la lane**, par
   #36371 seul ; les six résultats à un seul jeton du nom (#29533, #17073, #16231…) écartés.
2. **La sélection du lot n°42** (`select42.out`, `select42_20270101.py`) : douze candidates examinées une à une
   (jumeau Rust présent et jumeau C# absent sur `main`, lus par l'API `contents`). **Trois sont déjà prises** par
   d'autres lanes — `InformationTheory-04` par `myia-po-2028:claudish`, `Echelles-09` et `Complexity-03q` par
   `myia-po-2025:roo-extensions` — et aucune des trois ne se voit dans un titre ou un corps de lot.

## Limites, telles qu'elles sont

- Outil en ligne de commande, **pas un pas de plugin** : `nb_coder_plugin.STEPS` (spec, code, audit) est intact.
- Une issue **fermée** est jugée sur son titre et son corps seuls (ses commentaires ne sont pas lus) et ne bloque jamais.
- Le déploiement épinglé (`harness-b348f6f3`) ne porte pas ce fichier : l'usage en production demande une mise à jour
  du pin après fusion.
- La fusion demande l'approbation d'un autre compte (règle du dépôt du harnais) ; la lane ne s'approuve pas elle-même.
- Ce port **ne règle pas** `jsboige-mcp-servers#2261` (création de carnets par MCP) : ouvert, non commencé.
