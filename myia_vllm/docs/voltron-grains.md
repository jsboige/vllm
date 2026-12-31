# Grains de lecture Voltron

Un grain décrit une lecture bornée : une source, des étapes de resserrement, un contrat et une vérification locale. Le lanceur traite les grains un par un ; un lot de tâches peut toutefois être exécuté en parallèle par le service. Une expression régulière de capture lit d'abord les champs `extract` ; le modèle n'est interrogé que pour ceux qui restent manquants, sauf mesure explicite avec `--ask all`. Le lanceur ne programme aucun passage lui-même.

## Fichier de grain

Les fichiers JSON se trouvent par défaut dans `myia_vllm/configs/voltron_grains/`. Tous les fichiers du dossier sont validés avant sélection, même avec `--only` : un grain invalide bloque donc le dossier entier ; placer les grains expérimentaux dans un autre dossier. Les clés inconnues sont refusées :

- `name`, `repo`, `about` et éventuellement `caller` identifient le grain et son appelant.
- `source` choisit un fichier (`path` ou nom de variable d'environnement `path_env`), des journaux Docker (`docker_logs`) ou un point d'API REST GitHub (`gh_api`). `--source` permet de substituer un fichier local.
- `narrow` applique des étapes `segment`, `lines` et, pour `numbers`, `digest`. Aucun découpage automatique en morceaux : une donnée trop grande est refusée.
- `contract` choisit `extract`, `classify` ou `numbers`. Pour `extract`, `fields` associe chaque champ à une expression de ligne source et éventuellement une expression de capture à un groupe. `diff` n'est pas pris en charge.
- `max_stage` vaut `a` ou `b` ; le lanceur n'autorise pas de plafond supérieur. `budget` borne les tâches (32 au plus, 20 000 caractères par donnée).
- `admission` vaut `PROMOTE`, `MEASURE` ou `REJECT`. `MEASURE` exige `--measure` ; `REJECT` ne lit pas la source.

Les réponses sont contrôlées localement : pour `extract`, présence dans les données, ligne propre au champ et, lorsqu'elle existe, accord avec sa capture ; pour `classify` et `numbers`, vérification alignée sur la gate du service. Les comptes d'un digest sont calculés par script, non par le modèle. La gate numérique vérifie la présence des nombres, pas l'exactitude sémantique de chaque association dans le rapport.

## Utilisation

Depuis le dépôt :

```sh
python -I myia_vllm/scripts/testing/voltron_grains.py run
python -I myia_vllm/scripts/testing/voltron_grains.py run --only boot --fetch --show-data
python -I myia_vllm/scripts/testing/voltron_grains.py run --only boot --fetch --send --measure --force --ask all --state <dossier-hors-depot> --lane <machine>:<workspace>
```

Par défaut, aucun appel réseau ni écriture de trace : `--fetch` autorise la lecture d'une source externe au fichier, `--send` autorise les appels au service et exige un répertoire d'état hors dépôt. `--measure` implique une sonde hors compteur d'adoption et admet les grains à mesurer ; `--probe` seul ne lève pas cette admission. `--force` relance malgré une empreinte inchangée. Le nom de variable contenant la clé éventuelle se passe par `--key-env`, jamais sa valeur. `--show-data` affiche les données retenues : ne l'activer que lorsque leur affichage est approprié.

Chaque passage en mode `--send` produit une ligne JSONL dans l'état hors dépôt, avec les colonnes du ledger mini-tests et un objet `pass` détaillé. Avec `--show-data`, ce ledger contient aussi les données retenues : choisir son emplacement et ses droits en conséquence. L'empreinte d'un passage `ok` est conservée ; les envois partageant un répertoire d'état sont sérialisés par un verrou. Tout verrou existant, même vide ou ancien, bloque : après interruption, sa récupération est manuelle et nécessite de vérifier que son détenteur ne tourne plus. Ne jamais retirer un verrou pendant un passage actif. Une interruption entre l'écriture du ledger et celle des empreintes peut entraîner une nouvelle exécution : la reprise n'est pas exactement une fois. Les métriques de jetons sont celles du moteur local pendant la fenêtre de mesure : du trafic concurrent peut les contaminer ; elles ne mesurent pas les autres étages.

## Mesures du 29 décembre 2026

Sur le siège po-2028, le démarrage a été lu par les captures : 8 champs sur 8, aucun appel modèle, 0,247 s sur une passe. Le journal de démarrage était à environ 7 924 lignes de la fin ; la limite de lecture a été portée de 6 000 à 12 000 lignes, sans garantie qu'elle suffise indéfiniment.

Trois sondes forcées du mini sur ces huit champs ont chacune été classées `weak` : six valeurs acceptées et deux refusées par comparaison aux captures, à l'étage `a` ; les valeurs déterministes restaient disponibles. Chaque sonde a compté 645 jetons d'entrée et 124 de sortie sur le moteur local, en 1,90 à 2,03 s. Les refus portent sur une version précédée du mot « version » et une valeur de mémoire contenant aussi la durée de capture ; ils ne prouvent pas que le modèle ignore ces valeurs.

Trois sondes du digest, sur le même état du journal (122 refus : 90 `classify`, 32 `extract`, 119 à l'étage `a`, 3 à `b`), ont passé la gate numérique à l'étage `a`, en 0,86 à 1,06 s, avec 120 jetons d'entrée et 55 de sortie par sonde. Ce sont trois répétitions d'un même digest, pas une évaluation sur trois journaux indépendants ; le grain reste `MEASURE`.
