"""Liste tous les caracteres non ASCII hors liste blanche de proof43.py, dans un fichier markdown."""
import pathlib
import sys

AUTORISES = "—·’‘«»…éèêàâçîôûùüÉÈÀÇÎÔÛÜøØæÆß×÷≤≥≠±°∀∃∑∏∫√πℚ𝔽–→←↔≈≡∨∧¬⊂⊆∈∉ℕℤℝℂ∞∝∼≃≅⌊⌋⌈⌉ᵀ²³⁰¹⁴⁵⁶⁷⁸⁹ⁿℵ₀₁₂₃₄"

p = pathlib.Path(sys.argv[1])
texte = p.read_text(encoding="utf-8")
compte = {}
for n, ligne in enumerate(texte.split("\n"), 1):
    for ch in ligne:
        if ord(ch) > 127 and ch not in AUTORISES:
            compte.setdefault(ch, []).append(n)
for ch, ls in sorted(compte.items(), key=lambda kv: -len(kv[1])):
    print("U+%04X %r : %d fois (lignes %s)" % (ord(ch), ch, len(ls), ls[:12]))
print("total : %d caracteres distincts hors liste" % len(compte))
