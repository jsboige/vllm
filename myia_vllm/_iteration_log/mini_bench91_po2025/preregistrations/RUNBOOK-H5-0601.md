# H5 — ordre d'exécution de la passe du 06/01 (procédure d'exploitation)

Ce document est une **procédure d'exploitation**, pas une règle : il ne déplace aucune barre du
pré-enregistrement (`PREREGISTRATION-H5-quiz-socratique.md`, enregistré le 31/12 12:39Z) et ne
modifie pas le lanceur. Écrit le 02/01 07:40Z, avant tout appel.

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
3. Mémoire disponible **> 8 Gio** (règle de lane) et moteur mini `:5003` à 200.
4. **Dossier de sortie neuf** — jamais un dossier d'une autre passe.
5. Le corpus est lu dans `D:/dev/CoursIA` (lecture seule) au commit épinglé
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

S3 non joué (pas de réponse de po-2026, refus du relais) ⇒ **ces deux lignes sont omises** et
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
