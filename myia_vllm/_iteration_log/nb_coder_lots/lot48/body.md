[Origami Rust] Lot « Rust · vllm n°48 » — cinq jumeaux Rust (noyau `rust`)

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire 8285024498 — NLP-10 — Le classifieur naïf de Bayes écrit à la main : tokenisation, apprentissage, score hors échantillon, effet du lissage

  Cible : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/NLP/NLP-10-Classement-Texte-NaiveBayes-FromScratch-Python.ipynb`

- spec en commentaire 8285029577 — GROTH-12 — Cohomologie des faisceaux : le complexe de Čech, H^0 sur deux recouvrements, la séquence de Mayer-Vietoris et la condition de faisceau

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-12-CohomologieDesFaisceaux-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-12-CohomologieDesFaisceaux-Python.ipynb`

- spec en commentaire 8285026113 — GROTH-09 — Sites et topologies de Grothendieck : cribles couvrants, image inverse d'un crible, compatibilité des familles

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-09-Sites-Topologies-Python.ipynb`

- spec en commentaire 8285027831 — GROTH-10 — Faisceaux sur les espaces : restrictions, recollement, tiges et condition de faisceau

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-10-SheavesOnSpaces-Python.ipynb`

- spec en commentaire 8285031204 — LANGLANDS-03 — La chaîne de modularité vers Fermat : courbe de Frey et invariants b, j rationnel, table a_p de la courbe 11a1, descente de Ribet, lac `hecke_lean`

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/LANGLANDS-03-chaine-de-modularite-vers-fermat-Python.ipynb`

**Ce que portent les cinq specs**

- Le contrat de texte de la porte `rust-conformance` : la sortie de chaque cellule Rust est comparée à la sortie stockée de la cellule Python de même rang, caractère par caractère ; le tableau `Tolerances` de chaque spec déclare les seules cellules qui en sont exemptées, avec la grandeur comparée et la raison.
- Bibliothèque standard seule pour les cinq pages (aucune crate, aucune cellule `:dep`, aucun pont Python) ; aucun appel réseau, aucun solveur externe, aucun moteur tierce.
- Aucune des cinq pages ne trace de figure (mesuré sur les carnets de `origin/main`) : le jumeau Rust n'a donc aucun SVG à écrire.
- Les cellules qui lisent un lac sur le disque sont déclarées, cellule par cellule, dans le tableau `Tolerances` de leur spec : elles ne sont pas comparables côté Rust, qui cite les déclarations dans la note markdown et n'imprime rien. GROTH-09 : 2 et 4 (lac Lean) ; GROTH-10 : 2, 4 et 24 ; GROTH-12 : 2 et 16 ; LANGLANDS-03 : 18 (lac `hecke_lean`, inventaire de `Hecke/FltRoute.lean`).
- La cellule de comparaison scikit-learn de NLP-10 (12) est déclarée de même : elle n'a pas d'équivalent en bibliothèque standard seule.
- La cible 12c-grh (polynômes de Jensen) a été retirée avant la publication : ses écarts relatifs sont calculés à un niveau d'annulation numérique (de l'ordre de 1e-17), qu'un jumeau en bibliothèque standard seule ne peut pas reproduire au chiffre près. Elle reviendra dans un lot avec des lignes de tolérance déclarées.
- La cible GROTH-13 (Injectifs) a été retirée après le balayage de collisions : le jumeau Rust `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-13-Injectifs-Rust.ipynb` est déjà porté par la PR ouverte `jsboige/CoursIA#36493` (branche `feature/32251-groth13-rust`) ; une cible déjà portée est refusée à l'admission (mesure du lot 47, HMM-Viterbi). Elle est remplacée par LANGLANDS-03, dont le jumeau Rust est absent de `origin/main` (`0102d12fc562`), dont le jumeau C# est présent, et dont aucune PR ouverte ne porte le fichier.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles sont dites citées dans la note markdown qui précède la cellule, jamais dans la sortie.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
