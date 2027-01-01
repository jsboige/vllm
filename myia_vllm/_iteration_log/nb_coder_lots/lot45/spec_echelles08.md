[SPEC-DRAFT] Echelles-08-Temperature-Echelles-Thermiques : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb`

Spec portage C# -- Echelles-08-Temperature-Echelles-Thermiques — Échelles-08 : Température et échelles thermiques — le kelvin est une énergie déguisée, trois natures de température, une température est une largeur, les chiffres publiés du rayonnement, et une échelle d'énergie qui n'est pas une température de transition (lot C# · vllm n°45)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36404

## Objet

Jumeau C# du carnet Echelles-08 : le pont entre le kelvin et l'énergie, trois températures de natures différentes ramenées au même facteur de conversion, le facteur de Boltzmann tracé autour de l'énergie de Rydberg, les constantes et densités publiées du rayonnement recalculées depuis leur formule, puis un modèle d'ionisation qui contredit l'inférence « une échelle d'énergie fixe une température de transition ». La source contient 23 cellules, dont 8 de code (2, 5, 7, 10, 13, 16, 18, 21), mesurées dans le JSON du carnet : cinq cellules de démonstration (2, 7, 10, 13, 18) et trois exercices (5, 16, 21) qui n'impriment qu'une ligne chacun et **ne résolvent rien**. Les cellules 10 et 18 affichent en outre une figure chacune.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb` (23 cellules ; 8 de code ; 30 lignes de sortie non vides : 5 en cellule 2, 1 en cellule 5, 4 en cellule 7, 3 en cellule 10, 8 en cellule 13, 1 en cellule 16, 7 en cellule 18, 1 en cellule 21).
- Jumeau Rust, modèle de portage lu cellule par cellule et présent à HEAD `dbaee2537d7416d753c74e4edf5d6aac8af37ae8` du clone lu (blob `357ff0d235b59210ce73458d6672bb0fb5ae75b6`) : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb` (23 cellules, mêmes indices de code).
- Cible C# à créer : `MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb`.
- Noyau attendu : `.net-csharp` ; garder 23 cellules, les mêmes indices et types que la source.

La source importe `numpy` et `matplotlib` (cellules 10 et 18) : bibliothèque tierce, figures comprises. Côté C#, **bibliothèque standard .NET seule** — les deux figures y sont tracées à la main, en SVG de 900 × 450 pixels, et affichées par le noyau ; le `.net-csharp` rend une image `image/svg+xml` sans bibliothèque externe. Aucun tirage aléatoire, aucune lecture de fichier, aucun appel réseau, aucune mesure du temps, aucune directive de paquet.

**Les directives `using` vont toutes en tête de la première cellule de code** (cellule 2) : `System`, `System.Collections.Generic`, `System.Globalization`, `System.Linq`, `System.Text`. Une directive `using` placée après du code est refusée sous `dotnet-script` (erreur CS1529, mesuré le 1er janvier) ; dans le noyau `.net-csharp`, les `using` déclarés dans la première cellule de code restent valables pour les cellules suivantes (mesuré le 1er janvier sur huit cellules sans erreur). Seule la cellule 10 ajoute, en tête, `using Microsoft.DotNet.Interactive.Formatting;` : c'est la première cellule qui affiche une figure, elle déclare donc le type `PlotSvg` et son formateur.

**Les trois exercices restent des exercices.** La source ouvre trois fonctions dont le corps ne fait que rendre `None` ; en C#, une fonction locale non statique qui rend `double?` et ne rend que `null` : `double? temperature_de_planck(double G_N, double hbar, double c, double k)` (cellule 5), `double? sigma_par_integrale(IReadOnlyList<double> x)` (cellule 16), `double? temperature_de_mi_ionisation(double rapport, double energie = rydberg)` (cellule 21). Les deux commentaires de la source (« TODO étudiant : … » et « Indice : … ») sont repris tels quels ; aucune solution, aucun indice supplémentaire.

**Ordre des opérations.** La constante de Stefan-Boltzmann est calculée par la forme en `k` (π²k⁴ / (60 hbar³ c²)) et contrôlée par la forme en `h` (2π⁵k⁴ / (15 h³ c²)) ; la température effective du Soleil est la quatrième racine de L / (4πR² `sigma`) ; les deux racines de la loi de Wien sont obtenues par bissection sur une fonction décroissante, puis retrouvées par Newton à dérivée centrale (pas de récurrence, pas de forme fermée) ; la fraction ionisée est la forme fermée de l'énoncé, `2 / (1 + √(1 + 4/s))`, où `s` est le rapport de la concentration quantique à la densité de photons ; la mi-ionisation est la racine de `0,5 - x_e(T)` obtenue par bissection sur l'encadrement (1 000 K, 20 000 K). Ne pas remplacer ces calculs par des approximations, des tableaux pré-calculés ou des valeurs recopiées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# Échelles-08 — Température et échelles thermiques` | titre / navigation | Reprendre la cellule entière ; dans sa ligne de navigation, le lien ` · [jumeau Rust](Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb)` devient ` \| [jumeau Python](Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb) \| [jumeau Rust](Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb)` : c'est la forme mesurée sur le jumeau C# fusionné Echelles-06 du même dossier. Dans la même cellule, « **Environnement** : Python 3, NumPy et Matplotlib. » devient « **Environnement** : C# (`.net-csharp`) ; bibliothèque standard seule, les deux figures y sont tracées à la main. ». |
| 2 | `# Convertir entre kelvin et électron-volts, puis contrôler le pont par deux valeurs publiées` (tableau 1.1, p. 137) | démonstration (constantes, contrôles) | Les constantes définies (`k`, `N_A`, `c`, `h`, `electronvolt`, `G_N`, `m_e`, `rydberg`, puis `hbar = h / (2π)`), la culture invariante posée en tête, les deux outils de formatage (`F` pour un format invariant, `Sci` pour la notation scientifique à exposant minuscule signé sur deux chiffres), `k_eV`, `kelvin_par_eV`, `kT_300`, les deux valeurs publiées tronquées (`inverse_publie`, `incertitude_inverse`) et leurs deux écarts, les trois contrôles, puis les cinq lignes de sortie. |
| 5 | `def temperature_de_planck(G_N: float, hbar: float, c: float, k: float) -> float \| None:` | exercice | La fonction locale non statique `double? temperature_de_planck(double G_N, double hbar, double c, double k)`, les deux commentaires de la source, `return null;`, puis `Console.WriteLine("Exercice 1 à compléter.");` : rien d'autre, la source n'ouvre aucune solution. |
| 7 | `# Convertir trois températures de natures différentes, avec le même facteur de conversion.` | démonstration (conversions) | Les cinq constantes de la source (`T0`, `incertitude_T0`, `L_soleil`, `R_soleil`, `T_nominale`), `sigma` par la forme en `k`, `T_eff` par la quatrième racine, le contrôle de la source, la seconde voie `sigma_par_h` par la forme en `h` et son contrôle, puis les quatre lignes de sortie. |
| 10 | `# Tracer le facteur de Boltzmann à trois températures, autour d'une même énergie caractéristique.` | démonstration (figure) | `T_echelle = rydberg / k_eV`, la grille régulière de 401 points de 0 à 4 (le pas est `(fin - debut) / (nombre - 1)`, le dernier point vaut `fin`), la construction de la figure 1 en SVG 900 × 450, aux limites données par la source (énergies de `0` à `4`, facteur de `1e-16` à `1,5` en échelle logarithmique) : trois courbes, à `T_echelle`, à 20 000 K et à `T_nominale`, des graduations chiffrées tous les `0,5` en abscisse, la ligne pointillée de l'énergie de Rydberg, la légende et les deux noms d'axes ; le type `PlotSvg` et son formateur déclarés en tête de cellule, l'affichage de la figure par `display(new PlotSvg(svg_boltzmann));`, puis la boucle sur les trois températures (l'échelle de Rydberg, la température nominale, la température mesurée) : le rapport `E/kT` par les énergies et par les températures, son contrôle, et les trois lignes de sortie. |
| 13 | `# Recalculer les constantes et densités publiées, puis mesurer l'écart à la valeur publiée.` | démonstration (racines, densités) | `zeta3`, les deux outils de racine (bissection sur fonction décroissante, Newton à dérivée centrale par différence finie), l'écart relatif, les deux racines de Wien et la constante de Wien, les quatre contrôles de la source (deux écarts relatifs bornés, deux densités bornées par leurs incertitudes publiées), les deux contre-témoins (les deux racines par Newton, et une bissection appliquée à une fonction croissante qui doit rejoindre la borne haute), puis les huit lignes de sortie. |
| 16 | `def sigma_par_integrale(x: np.ndarray) -> float \| None:` | exercice | La fonction locale non statique `double? sigma_par_integrale(IReadOnlyList<double> x)`, les deux commentaires de la source, `return null;`, puis `Console.WriteLine("Exercice 2 à compléter.");` : rien d'autre. |
| 18 | `# Résoudre le modèle d'ionisation, tracer la fraction ionisée, comparer les deux échelles.` | démonstration (modèle, figure) | La densité de baryons et `eta`, les trois fonctions locales non statiques du modèle (`densite_photons`, `concentration_quantique`, `fraction_ionisee`), la grille de 301 points de 3 000 K à 6 000 K, la fraction calculée point par point, les contrôles point par point (croissance, fraction inférieure à 1), l'encadrement (1 000 K, 20 000 K) et son contrôle de changement de signe, la mi-ionisation par bissection, la construction de la figure 2 en SVG 900 × 450, aux limites données par la source (températures de 3 000 K à 6 000 K, fraction de `0` à `1,02` ; graduations chiffrées tous les 500 K et tous les `0,2`, la ligne pointillée de `x_e = 0,5`, le point de mi-ionisation, la flèche de l'échelle de Rydberg, la légende, les deux noms d'axes) ; l'affichage par `display(new PlotSvg(svg_ionisation));`, puis les sept lignes de sortie. |
| 21 | `def temperature_de_mi_ionisation(rapport: float, energie: float = rydberg) -> float \| None:` | exercice | La fonction locale non statique `double? temperature_de_mi_ionisation(double rapport, double energie = rydberg)`, les deux commentaires de la source, `return null;`, puis `Console.WriteLine("Exercice 3 à compléter.");` : rien d'autre. |

Les cellules markdown sont reprises, sauf ces deux adaptations, toutes deux dans la cellule 0 (la ligne de navigation et la ligne d'environnement décrites plus haut). Aucun autre texte n'est réécrit : les chiffres cités par la prose (3 762 K, 42, 157 888 K, 410,7(3), 4,645(4)e-34, 11,902 35) sont ceux de l'exécution de la source et restent valables, la seconde voie ne changeant ni ces valeurs ni leurs arrondis.

Aucun identifiant Python (`def`, `pass`, `print`, `range`, `len`, `np.ndarray`) ne subsiste dans une consigne ni dans un commentaire C#. Les deux figures sont tracées à la main : aucune bibliothèque de tracé, aucun `matplotlib`, aucun `numpy` n'est nommé dans le jumeau.

Le `README.md` du dossier porte la page en ligne 56 : `[Échelles-08 — Température et échelles thermiques](…-Python.ipynb) · [jumeau Rust](…-Rust.ipynb) relie le kelvin à l'énergie…` — lui ajouter, à la suite du lien Rust, ` · [jumeau C#](Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb)` ; puis, à la ligne suivante et selon la forme des dossiers voisins (Echelles-03 à Echelles-06), le paragraphe : « Le jumeau [Échelles-08 en C#](Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb) suit le même parcours sous le kernel `.net-csharp` (.NET Interactive), avec la seule bibliothèque standard .NET : les huit cellules de code rendent les mêmes sorties que la version Python, les deux figures y sont tracées à la main, et les trois exercices sont les mêmes. »

## Amorce du spécifieur

Amorce exécutée par `dotnet-script` (SDK .NET 10.0.116), bibliothèque standard seule, culture invariante posée au début et imposée à chaque formatage ; puis découpée en huit cellules et rejouée dans le noyau `.net-csharp` : zéro erreur, les mêmes 30 lignes, deux figures affichées en `image/svg+xml` (cellules 10 et 18) et aucun texte de figure dans les sorties. Chaque fonction reste dans la cellule dont le texte l'explique.

### Sortie observée — la source (commitée, cellules mises bout à bout)

```text
Constante de Boltzmann : 8.617333262e-05 eV/K ; la table donne 8.617 333 262... e-5 (écart relatif +1.7e-11).
1 eV correspond à 11604.5 K ; 1 K correspond à 0.086173 meV.
Produit N_A k : 8.314462618 J/(mol K).
À 300 K, kT = 0.025852 eV ; son inverse vaut 38.681727 eV^-1 ; la table donne [38.681 740(22)]^-1 eV.
Écart relatif sur cet inverse : -3.3e-07 ; incertitude relative annoncée : 5.7e-07.
Exercice 1 à compléter.
Mesurée : T0 = 2.7255 ± 0.0006 K, soit k T0 = 0.2349 ± 0.0001 meV.
Sortie de modèle : T_eff = 5772.0 K pour L et R nominaux ; la table annonce 5772 K.
Échelle : l'énergie de Rydberg, 13.6057 eV, correspond à 157 888 K.
Constante de Stefan-Boltzmann recalculée : 5.670374419e-08 W m^-2 K^-4.
T = 157 887.51 K ; kT = 13.6057 eV ; E/kT = 1 ; facteur à E = Rydberg : 10^(-0.4)
T = 5 772.00 K ; kT = 0.497392 eV ; E/kT = 27.354 ; facteur à E = Rydberg : 10^(-11.9)
T = 2.73 K ; kT = 0.000234865 eV ; E/kT = 57929.7 ; facteur à E = Rydberg : 10^(-25158.6)
sigma recalculée : 5.670374419e-08 W m^-2 K^-4 ; écart relatif +3.3e-11.
x au pic : par longueur d'onde 4.965114 ; par fréquence 2.821439.
b recalculée : 2.897771955e-03 m K ; écart relatif +6.4e-11.
Pic du Soleil : 502.0 nm ; pic du fond diffus : 1.0632 mm.
kT0/(hbar c) : 11.90235 cm^-1 ; la note donne 11.902 35 (T/2.7255)/cm.
n_gamma : 410.7268 cm^-3 ; publié 410.7(3) ; écart relatif +6.5e-05.
Énergie volumique : 0.26057 eV cm^-3 ; la table donne environ 0.260.
Masse volumique : 4.64509e-34 g cm^-3 ; publié 4.645(4)e-34 ; écart relatif +2.0e-05.
Exercice 2 à compléter.
Rapport baryons/photons : eta = 6.123e-10, soit 1.633e+09 photons par baryon.
Fraction ionisée : 3000 K, 0.0040 ; 3500 K, 0.1435 ; 4000 K, 0.8649 ; 4500 K, 0.9973 ; 5000 K, 0.9999 ; 6000 K, 1.0000
La moitié de l'hydrogène est ionisée à T = 3762.1 K dans ce modèle.
À T = 157 888 K, il reste 8.9e-16 d'atomes.
Rapport des deux températures : 157 888 / 3762.1 = 42.0.
À la mi-ionisation : concentration quantique 5.572e+20 cm^-3 ; baryons 661.4 cm^-3 ; rapport 8.424e+17.
chi/(k T) = 41.97 ; ln(2 n_Q/n_b) = 41.97.
Exercice 3 à compléter.
```

### Sortie observée — l'amorce (1er janvier, même ordre)

```text
Constante de Boltzmann : 8.617333262e-05 eV/K ; la table donne 8.617 333 262... e-5 (écart relatif +1.7e-11).
1 eV correspond à 11604.5 K ; 1 K correspond à 0.086173 meV.
Produit N_A k : 8.314462618 J/(mol K).
À 300 K, kT = 0.025852 eV ; son inverse vaut 38.681727 eV^-1 ; la table donne [38.681 740(22)]^-1 eV.
Écart relatif sur cet inverse : -3.3e-07 ; incertitude relative annoncée : 5.7e-07.
Exercice 1 à compléter.
Mesurée : T0 = 2.7255 ± 0.0006 K, soit k T0 = 0.2349 ± 0.0001 meV.
Sortie de modèle : T_eff = 5772.0 K pour L et R nominaux ; la table annonce 5772 K.
Échelle : l'énergie de Rydberg, 13.6057 eV, correspond à 157 888 K.
Constante de Stefan-Boltzmann recalculée : 5.670374419e-08 W m^-2 K^-4.
T = 157 887.51 K ; kT = 13.6057 eV ; E/kT = 1 ; facteur à E = Rydberg : 10^(-0.4)
T = 5 772.00 K ; kT = 0.497392 eV ; E/kT = 27.354 ; facteur à E = Rydberg : 10^(-11.9)
T = 2.73 K ; kT = 0.000234865 eV ; E/kT = 57929.7 ; facteur à E = Rydberg : 10^(-25158.6)
sigma recalculée : 5.670374419e-08 W m^-2 K^-4 ; écart relatif +3.3e-11.
x au pic : par longueur d'onde 4.965114 ; par fréquence 2.821439.
b recalculée : 2.897771955e-03 m K ; écart relatif +6.4e-11.
Pic du Soleil : 502.0 nm ; pic du fond diffus : 1.0632 mm.
kT0/(hbar c) : 11.90235 cm^-1 ; la note donne 11.902 35 (T/2.7255)/cm.
n_gamma : 410.7268 cm^-3 ; publié 410.7(3) ; écart relatif +6.5e-05.
Énergie volumique : 0.26057 eV cm^-3 ; la table donne environ 0.260.
Masse volumique : 4.64509e-34 g cm^-3 ; publié 4.645(4)e-34 ; écart relatif +2.0e-05.
Exercice 2 à compléter.
Rapport baryons/photons : eta = 6.123e-10, soit 1.633e+09 photons par baryon.
Fraction ionisée : 3000 K, 0.0040 ; 3500 K, 0.1435 ; 4000 K, 0.8649 ; 4500 K, 0.9973 ; 5000 K, 0.9999 ; 6000 K, 1.0000
La moitié de l'hydrogène est ionisée à T = 3762.1 K dans ce modèle.
À T = 157 888 K, il reste 8.9e-16 d'atomes.
Rapport des deux températures : 157 888 / 3762.1 = 42.0.
À la mi-ionisation : concentration quantique 5.572e+20 cm^-3 ; baryons 661.4 cm^-3 ; rapport 8.424e+17.
chi/(k T) = 41.97 ; ln(2 n_Q/n_b) = 41.97.
Exercice 3 à compléter.
```

Sur les 30 lignes : **30 identiques à la source, mot pour mot, position par position**. Les deux figures ne sont pas comparées à celles de la source : la source les rend en PNG par `matplotlib`, le jumeau les trace à la main en SVG ; l'organe de figures du harnais lit les deux SVG du jumeau et n'y relève aucun constat (24 190 caractères pour la figure 1, 6 588 pour la figure 2). La source affiche en outre, devant la première ligne de texte de chacune de ces deux cellules, la représentation textuelle de son objet figure (`<Figure size 900x450 with 1 Axes>`) : le jumeau n'imprime pas cette ligne, il affiche une image.

**La ligne la plus fine est stable (mesuré le 1er janvier).** La ligne qui annonce ce qu'il reste d'atomes imprime `8.9e-16`, alors que la valeur exacte `1/s` vaut `8.77e-16` : l'écart vient de l'arrondi de `1 + 4/s`, puis de la racine. Huit ordres différents de la même formule fermée — produit et quotient réorganisés, racine plus un ou racine moins un, `4/s` porté par une variable, forme `1 / (0,5 * (1 + racine))` — donnent tous `8.9e-16`. Aucune tolérance n'est donc nécessaire : les 30 lignes sont identiques au chiffre près.

**Entrée changée (mesuré, dans les deux langues).** `T_nominale` ramenée de 5 772 K à 5 773 K : deux lignes bougent, dans le même ordre et avec les mêmes valeurs des deux côtés (« Sortie de modèle : … la table annonce 5773 K. » et « T = 5 773.00 K ; kT = 0.497479 eV ; E/kT = 27.3493 ; … »), et les contrôles tiennent encore. `T0` ramenée de 2,7255 K à 2,7256 K : dans les deux carnets l'exécution s'arrête au même endroit — la ligne de la température mesurée et la ligne du facteur de Boltzmann bougent identiquement, puis la source lève son `AssertionError` et le jumeau son `InvalidOperationException` sur le même contrôle d'écart.

## Acceptation

- **Équivalence mesurée** : les sorties de la source, cellule par cellule, comparées à l'exécution de l'amorce — **30 lignes sur 30 identiques**. Cellules 5, 16 et 21 : une ligne chacune, identique.
- **Assertions de la source** : toutes sont portées et actives — cellule 2 : l'écart relatif de `k` en eV/K sous `1e-9`, l'écart de l'inverse de `kT` à 300 K sous l'incertitude relative publiée ; cellule 7 : l'écart de `T_eff` à la température nominale sous `1e-3` ; cellule 13 : l'écart relatif de la constante de Wien et celui de `sigma` sous `1e-9`, puis l'écart de `n_gamma` borné par l'incertitude publiée `(3)` et celui de `rho_gamma` par l'incertitude `(4)` ; cellule 18 : la croissance de la fraction sur les 301 points, la fraction inférieure à 1, et le changement de signe de `0,5 - x_e(T)` sur l'encadrement.
- **Seconde route** : chaque cellule de sortie porte un contrôle supplémentaire qui lève `InvalidOperationException` (`System.Diagnostics.Debug.Assert` ne contrôle rien sous `dotnet-script`). Cellule 2 : les deux sens de la conversion sont inverses l'un de l'autre (`kelvin_par_eV * k_eV = 1`). Cellule 7 : la constante de Stefan-Boltzmann par sa forme en `h`. Cellule 10 : le rapport `E/kT` calculé par les énergies (eV/eV) et par les températures (K/K). Cellule 13 : les deux racines de Wien par Newton, et une bissection appliquée à une fonction croissante qui doit rejoindre la borne haute — un contre-témoin de la méthode. Cellule 18 : la loi d'action de masse à la mi-ionisation, `chi/(kT) = ln(2 n_Q / n_b)`, vérifiée **sans** la forme fermée que l'énoncé donne pour `x_e`. Aucun contrôle ne redit la formule qu'il vérifie, aucun ne compare à une constante recopiée de la sortie Python.
- **Contrôle actif** (mesuré le 1er janvier) : onze copies de l'amorce, chacune avec une seule route ou une seule assertion faussée, s'arrêtent sur le contrôle attendu — constante `k` en eV/K falsifiée : 0 ligne ; inverse de `kT` tronqué : 0 ligne ; produit des deux conversions faussé : 0 ligne ; forme en `h` de la constante : 6 lignes ; exposant de la température effective : 6 lignes ; seconde voie du rapport `E/kT` : 10 lignes ; signe de la mise à jour de Newton : 13 lignes ; branche de la bissection : 13 lignes, arrêtée par le contrôle d'écart relatif de la constante de Wien ; encadrement de la mi-ionisation : 22 lignes ; sens de la grille : 22 lignes ; forme fermée de la fraction ionisée : 27 lignes. L'amorce intacte s'exécute sans erreur (code de retour 0, rien sur stderr) et imprime ses 30 lignes.
- **Figures** : les deux figures sont du SVG écrit à la main par le carnet, en 900 × 450 pixels, jamais dessinées par une bibliothèque tierce et jamais imprimées en texte. Le type `PlotSvg` et son formateur sont déclarés dans la première cellule qui affiche une figure (cellule 10) ; la cellule 18 se contente d'appeler `display(new PlotSvg(svg_ionisation));`. Chaque figure a un cadre, des graduations chiffrées sur ses deux axes, des noms d'axes, et la figure 2 un repère de mi-ionisation ; l'organe de figures du harnais ne doit relever aucun constat sur les deux.
- **Sorties et idiomes** : garder les nombres de la source et leur présentation (point décimal, culture invariante, largeurs de champ fixes, notation scientifique à exposant minuscule signé sur deux chiffres, groupes de milliers séparés par une espace) ; un nombre n'est jamais rendu par une classe utilitaire qui imiterait la représentation Python.
- **Exercices** : cellules 5, 16 et 21 compilables, deux commentaires de la source et une ligne chacune, aucune solution ni indice ajouté, aucune fonction ajoutée.
- **Structure** : 23 cellules, 8 de code, mêmes indices et types ; fonctions dans leur cellule explicative ; pas d'ajout ni retrait de cellule. Aucune annotation nullable dans le code : aucune directive `#nullable`.
- **Prose** : les deux adaptations markdown (cellule 0 : navigation et environnement) ont été appliquées à un brouillon complet du jumeau et passées à l'organe de claims du dépôt, comme le harnais le fait : zéro signalement nouveau.
- **Culture** : poser `DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sur `InvariantCulture` au début de la cellule 2 ; formatages explicites en culture invariante.
- **Périmètre et alarme** : deux figures, donc les règles d'échelle et de tolérance de figures s'appliquent ; pas de hasard, de lecture de fichier, de réseau appelé ni de mesure du temps dans les huit cellules de code.
- **Fiche de paire** : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, engines Python « `numpy` et `matplotlib` » et C# « bibliothèque standard .NET seule », `implementation_independence: independent-rewrite`. Dans `known_differences`, nommer les deux figures tracées à la main en SVG à la place des PNG de la source, et la représentation textuelle de figure de la source, non reproduite.
- **Liens entrants** : ligne de navigation de la cellule 0 du jumeau C# et ligne 56 du `README.md` comme décrits, plus le paragraphe du `README.md` ; sur la page Python, la même ligne de navigation reçoit ` · [jumeau C#](Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb)` à la suite du lien Rust ; ne pas modifier le jumeau Rust.
- **Empreintes mesurées** : blob source `99052b23b427621cd069d6f83bdc85550b94881f` ; commit d'introduction `34f40f3677e447562209339078fa14ace48e956c` ; arbre de ce commit `528c97d0a007d0b2ef1af098f303702d76723845`.

---

*Inventaire et sorties établis à partir du JSON du carnet source et du jumeau Rust lus cellule par cellule ; les trente lignes de texte ont été comparées position par position ; les onze copies falsifiées et les deux entrées changées ont été exécutées dans les deux langues. La spec n'affirme pas que le jumeau C# a été créé ni que les liens entrants ont déjà été modifiés.*
