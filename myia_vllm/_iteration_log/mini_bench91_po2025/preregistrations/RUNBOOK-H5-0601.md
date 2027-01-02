# H5 — ordre d'exécution de la passe du 06/01 (procédure d'exploitation)

Ce document est une **procédure d'exploitation**, pas une règle : il ne déplace aucune barre du
pré-enregistrement (`PREREGISTRATION-H5-quiz-socratique.md`, enregistré le 31/12 12:39Z) et ne
modifie pas le lanceur. Écrit le 02/01 07:40Z, avant tout appel ; complété le 02/01 12:55Z des
réponses de claudish (10:52Z), po-2026 (09:07Z) et ai-01 (08:49Z).

Le lanceur reste celui dont le sha256 est écrit dans l'addendum A1 :
`../scripts/h5_quiz_live.py`, sha256 `5b47abe7e6b5a8d2e86b1c82452aacfddc8f3ff52a66d142f702a576d092dcea`.

## 1. Préalables

1. Branche `po2025/h5-quiz-socratique-20270102` cochée (le clone principal otherwise sur `main`).
2. **`GO.json`** — le verdict de la porte de capacité, **transcrit tel quel** depuis ce qu'ai-01
   enregistre (il est le siège qui sert le moteur, donc lui qui lit la porte) :
   `{"verdict": "green"}` ou `{"verdict": "yellow"}`. Le mot est celui du JSON de
   `swift_capacity_gate.py`. `"red"` attend 15 minutes au plus puis la passe est « non joué » ; un
   verdict absent ou `unknown` n'est pas un go. **L'original du verdict est conservé dans le
   journal de la passe** (le `GO.json` local est une transcription, pas une décision).
   Réponse d'ai-01:vllm (02/01 08:49Z) : il **annonce la passe sur `workspace-vllm` et publie le
   verdict de la porte (`GO.json`, `green` ou `yellow`) avant le premier appel** ; si le verdict
   n'est ni `green` ni `yellow`, il le dit dans l'annonce ⇒ pas de go.
3. **Clé enseignante** — la clé de ce siège n'atteint **pas encore** `swift-1.5-27b` : claudish
   l'y ajoute au redémarrage drainé du hub de la nuit du 2 au 3/01 et écrit quand c'est en
   service (réponse du 02/01 10:52Z). Tant que la clé ne l'atteint pas, `teacher` sort 2 :
   fenêtre non ouverte. **Jamais plus de 2 appels simultanés pour H5** (la clé en permet 4 ;
   claudish demande 2 pour H5, le moteur servant aussi le Haiku de huit machines).
4. Mémoire disponible **> 8 Gio** (règle de lane) et moteur mini `:5003` à 200.
5. **Dossier de sortie neuf** — jamais un dossier d'une autre passe.
6. Le corpus est lu dans `D:/dev/CoursIA` (lecture seule) au commit épinglé
   `b19711be8399e1e5813fe7bc7e05dbdc8040f781` ; les quatre blobs sont épinglés dans le lanceur et
   vérifiés par la commande `corpus`.

## 2. Ordre

```text
python -I h5_quiz_live.py corpus --out OUT/corpus.json

python -I h5_quiz_live.py teacher --go GO.json --out OUT/H5-questions.json

python -I h5_quiz_live.py student --arm s1 --pass 1 --questions OUT/H5-questions.json --out OUT/s1-p1.jsonl
python -I h5_quiz_live.py student --arm s1 --pass 2 --questions OUT/H5-questions.json --out OUT/s1-p2.jsonl
python -I h5_quiz_live.py student --arm s2 --pass 1 --questions OUT/H5-questions.json --out OUT/s2-p1.jsonl
python -I h5_quiz_live.py student --arm s2 --pass 2 --questions OUT/H5-questions.json --out OUT/s2-p2.jsonl
python -I h5_quiz_live.py student --arm s3 --pass 1 --questions OUT/H5-questions.json --out OUT/s3-p1.jsonl
python -I h5_quiz_live.py student --arm s3 --pass 2 --questions OUT/H5-questions.json --out OUT/s3-p2.jsonl

python -I h5_quiz_live.py control --go GO.json --questions OUT/H5-questions.json --out OUT/control.jsonl

python -I h5_quiz_live.py journal-check --since <UTC ISO de la passe> --out OUT/journal.json

python -I h5_quiz_live.py grade --questions OUT/H5-questions.json \
        --records OUT/s1-p1.jsonl OUT/s1-p2.jsonl OUT/s2-p1.jsonl OUT/s2-p2.jsonl \
                  OUT/s3-p1.jsonl OUT/s3-p2.jsonl \
        --control OUT/control.jsonl --control-tokens OUT/control.jsonl.tokens.json \
        --journal OUT/journal.json --out OUT/RESULTS-H5.json
```

S3 n'est joué que sur **admission explicite de po-2026:vllm donnée le jour même** (borne et
créneau : il mesure la marge de son siège avant de s'engager ; réponse du 02/01 09:07Z — pas
d'engagement de disponibilité à l'avance, 5,21 Gio disponibles ce jour-là, et il veut vérifier
avant tout engagement le plafond 1 536/2 048 et la capacité effective pour les prompts longs).
Sans cette admission (ou refus du relais) S3 est **non joué** : **ces deux lignes sont omises** et
`--records` ne cite que S1 et S2 ; le rapport le dit (« S3 non joué »), la règle de lecture le
prévoit déjà.

## 3. Ce que chaque sortie décide

| commande | code | sens |
|---|---|---|
| `teacher` | 0 | les questions sont écrites |
| | 2 | la clé n'atteint pas l'enseignant ⇒ **fenêtre non ouverte**, la passe s'arrête ici |
| | 3 | aucun go enregistré |
| | 4 | budget gros atteint |
| | 5 | deux carnets ou plus non joués ⇒ passe non jouée |
| | 6 | deux appels ont échoué ; les questions déjà écrites sont conservées |
| `student` | 0 | bras joué |
| | 3 | membre ou hôte pas prêt après 15 min |
| | 5 | aucun carnet jouable |
| `control` | 6 | arrêté par le budget (les réponses obtenues sont conservées) |
| `grade` | 0 | toujours ; **le verdict est dans le JSON** |

## 4. Ce qu'il faut écrire avant de continuer

- **Addendum A1, avant le premier appel élève** : l'horloge du **premier appel enseignant** et le
  **sha256 de `H5-questions.json`**, **commité** (le fichier est produit par `teacher`, son
  empreinte se calcule juste après). L'addendum se complète, il ne s'amende pas.
- `H5-questions.json` est **commité** (il ne contient aucun texte de modèle : ce sont des
  questions, des options, des références et des indices).

## 5. Rendu

`RESULTS-H5.md` dans le dossier du banc (`myia_vllm/_iteration_log/mini_bench91_po2025/`), un
commentaire sur #1086, un sur #1030, un post sur le tableau du siège.

Un refus du relais est « non mesuré », jamais un succès ; un bras dont plus de la moitié des
questions porteuses du texte du carnet sont refusées est « non joué » : c'est la route qui est
mesurée, pas le mini.
