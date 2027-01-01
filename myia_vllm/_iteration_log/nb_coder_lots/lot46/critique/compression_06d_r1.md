# Compression-06d — first critic verdict rejected, the grain repaired in-run, second verdict approved (one non-blocking remark)

**Grain**: `issue-36437-764889e0`, spec comment **8277043601**. Run started 08:38:38Z. `glm-5.3-critic`, served by MiniMax-M3.1-Flash for the first verdict, **DeepSeek Flash PAYG** for the second (failover notice in each run file).

## First verdict — `reject`, 08:54:22Z

Two findings, both `cell 0`:

> - **major** — « La ligne « **Noyau** : `python3` » de la SOURCE a été remplacée par « **Noyau** : `rust` », sans modification autorisée par les exceptions de prose de la spec. L'Acceptation exige la reprise intégrale des seize cellules markdown, hormis la cellule 19 et la ligne README explicitement documentées ; elle impose aussi que le reste de la cellule 0 soit repris à l'identique. […] Retablir « **Noyau** : `python3` », ou faire explicitement autoriser cette troisième exception. »
> - **minor** — « Altération textuelle non justifiée : « Les two ne se réduisent pas » remplace « Les deux ne se réduisent pas » dans la SOURCE. […] il faut le corriger en « Les deux ». »

The major is exact: the spec's « Lien entrant » clause said the rest of cell 0 is reproduced as-is, and the only prose exceptions were cell 19 and README line 138 — the source's `**Noyau** : `python3`` line was not among them. The wording came from the measured convention « the twin's environment line names the twin's kernel » (Echelles-08-Rust replaces its clause in place), written into the spec for other pages but **not** authorised for this one. The minor is the grain's own typo on a word of the source.

## The repair, in the grain's own run

The built notebook was rebuilt (`nb_36437_built.r0.ipynb` 08:53:30Z → `nb_36437_built.ipynb` 08:55:54Z) and the second verdict, **finished 08:56:49Z** (48.0 s, started 08:55:58Z), is `approve` with **one `minor`, non-blocking**, `cell 13`:

> « Écart de prose non déclaré : « Que devient la borne `None` de la section 1 » (SOURCE) devient « la borne `Option::None` » (LIVRABLE). […] soit revenir au mot de la SOURCE, soit la déclarer comme troisième exception dans la PR. Non bloquant. »

Measured on the approved build (`nb_36437_built.ipynb`, 08:55:54Z):

- cell 0 ends « **Prérequis** : … **Durée** : une séance. **Noyau** : `python3`. » — the source's line, restored; the kernelspec is `rust` (`metadata.kernelspec.name = "rust"`), which is an execution setting, not prose;
- cell 0 carries « **Les deux** ne se réduisent pas l'un à l'autre dans ce qui suit. » — the typo is gone;
- cell 13 writes « la borne `Option::None` »; cell 5 keeps « le mélange renvoie `None` ».

## Spec version 3 (comment 8277043601, 08:59:43Z, 19 558 chars)

The spec was realigned on the approved build:

- the **`Noyau` line is not an exception**: both notebooks keep the source's « **Noyau** : `python3` »; the twin's `rust` kernelspec is a metadata of the notebook, not a prose line. (An intermediate version of the comment, live from 08:58:20Z to 08:59:43Z, had authorised « **Noyau** : `rust` » in the twin; it was withdrawn the moment the approved build was read.)
- the **third exception** is cell 13: the twin's exercise hint says « la borne `Option::None` » (a Rust statement; `Option::None` is the Rust variant), the rest of the cell word for word; « Les deux » stays in both notebooks — no word substituted.

## The lesson

The convention « the twin's cell 0 names its own kernel » is measured on a page whose environment line is a *replaced clause* (Echelles-08); it does not cover a **source line kept in the twin**. Where the source says `**Noyau** : `python3``, the twin keeps the line, and the kernelspec carries the truth. Declaring an exception is only possible where the spec names it — a convention copied from a sibling page has to be written into the page's own prose exceptions, or it is an undeclared change.
