"""mpl_limits.py : mesurer sur ce siège les LIMITES que matplotlib prend par defaut
(marges) pour les quatre formes de figure du lot 37, pour ecrire la regle dans les specs.

Aucune figure n'est affichee (Agg) ; quatre nombres par essai sont imprimes.
"""
import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
out = {"matplotlib": matplotlib.__version__, "xmargin": matplotlib.rcParams["axes.xmargin"],
       "ymargin": matplotlib.rcParams["axes.ymargin"]}

# 1. SERRE-07 : ax.hist(density=True) + deux courbes + annotation flechee
fig, ax = plt.subplots(figsize=(10, 5))
rng = np.random.default_rng(0)
deltas = np.clip(rng.gamma(2.0, 0.5, 2000), 0, 3)
xs = np.linspace(0.02, 3, 200)
ax.hist(deltas, bins=40, range=(0, 3), density=True, alpha=0.55, color="#4477aa")
ax.plot(xs, xs * np.exp(-xs ** 2 / 2) * 0.5, lw=2.2)
ax.plot(xs, np.exp(-xs), "--")
out["s07_hist_density"] = {"xlim": ax.get_xlim(), "ylim": ax.get_ylim()}

# 2. SERRE-16 : deux panneaux, plot en points-segments, axhline(1.0), echelle log en x
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
X = [1e2, 1e3, 1e4, 1e5, 1e6]
axes[0].plot(X, [0.8, 0.9, 0.95, 0.98, 0.99], "o-", label="a = 1")
axes[0].plot(X, [1.2, 1.1, 1.05, 1.02, 1.01], "s--", label="a = 3")
axes[0].axhline(1.0, color="black", linestyle="--")
axes[0].set_xscale("log")
out["s16_panel_q4"] = {"xlim": axes[0].get_xlim(), "ylim": axes[0].get_ylim()}

# 3. SERRE-27 : deux nuages (scatter), y log, grille, annotations
fig, ax = plt.subplots(figsize=(10, 5))
d = np.array([2, 3, 5, 6, 7, 10, 11, 13, 61, 97])
x1 = np.array([3, 2, 9, 5, 8, 19, 10, 649, 1766319049, 62809633])
impair = np.array([False, True, True, False, False, False, True, True, True, True])
ax.scatter(d[impair], x1[impair], s=22, label="impaire")
ax.scatter(d[~impair], x1[~impair], s=22, label="paire")
ax.set_yscale("log")
out["s27_scatter_logy"] = {"xlim": ax.get_xlim(), "ylim": ax.get_ylim()}

# 4. SERRE-30 : semilogy en points-segments + vlines gris pointillees
fig, ax = plt.subplots(figsize=(9, 4.5))
Ns = np.arange(0, 101)
p = 1.0 / (4 * np.sqrt(3) * (Ns + 1)) * np.exp(np.pi * np.sqrt(2 * (Ns + 1) / 3))
p[0] = 1
ax.semilogy(Ns, np.maximum(p, 1e-3), "o-", color="navy", ms=3, label="p(n)")
g = np.array([1, 2, 5, 7, 12, 15, 22, 26, 35, 40, 51, 57, 70, 77, 92])
ax.vlines(g, 1e-3, 10, color="grey", linestyle=":", label="pentagonaux")
out["s30_semilogy_vlines"] = {"xlim": ax.get_xlim(), "ylim": ax.get_ylim()}

# 5. lot 36 (SERRE-26, rejet sur ce point) : step cumule 0.1 -> 1/6, x log 10..100000
fig, ax = plt.subplots(figsize=(9, 4.5))
paliers = np.array([10, 100, 1000, 10000, 100000])
cum = np.linspace(0.1, 1 / 6, 5)
ax.step(paliers, cum, where="post")
ax.set_xscale("log")
out["s26_step_logx"] = {"xlim": ax.get_xlim(), "ylim": ax.get_ylim()}

print(json.dumps(out, ensure_ascii=False, indent=1))
