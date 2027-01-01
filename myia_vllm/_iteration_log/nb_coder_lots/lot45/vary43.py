"""Preuve qu'une entree changee deplace la sortie (et que les controles tiennent encore) : copie de l'amorce ou UNE
entree est remplacee, execution, puis comparaison des lignes avec la sortie de l'amorce intacte.

Usage : python -I vary43.py <amorce.csx> <nom>=<ancien texte>||<nouveau texte> [...]
Ecrit <amorce>_vary_<nom>.csx/.out/.err a cote de l'amorce. Chaque <ancien texte> doit se trouver exactement une fois.
"""
import os
import pathlib
import subprocess
import sys

DOTNET_SCRIPT = "C:/Users/MYIA/.dotnet/tools/dotnet-script.exe"


def run(csx):
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ";C:/Program Files/dotnet;C:/Users/MYIA/.dotnet/tools"
    return subprocess.run([DOTNET_SCRIPT, str(csx)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          cwd=str(csx.parent), env=env, timeout=900)


def lines(text):
    return [l for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def main():
    amorce = pathlib.Path(sys.argv[1])
    text = amorce.read_text(encoding="utf-8")
    base = amorce.name[:-4]
    ref = run(amorce)
    ref_lines = lines(ref.stdout)
    print("intacte : rc=%d | %d lignes" % (ref.returncode, len(ref_lines)))
    for spec in sys.argv[2:]:
        name, _, mutation = spec.partition("=")
        old, sep, new = mutation.partition("||")
        n = text.count(old)
        if not sep or not name or n != 1:
            print("REFUS %s : texte a remplacer trouve %d fois (attendu 1)" % (name, n))
            continue
        var = amorce.with_name("%s_vary_%s.csx" % (base, name))
        var.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        p = run(var)
        var.with_name("%s_vary_%s.out" % (base, name)).write_text(p.stdout, encoding="utf-8", newline="\n")
        var.with_name("%s_vary_%s.err" % (base, name)).write_text(p.stderr, encoding="utf-8", newline="\n")
        got = lines(p.stdout)
        moved = [l for l in got if l not in set(ref_lines)]
        gone = [l for l in ref_lines if l not in set(got)]
        print("--- variation %s : rc=%d | %d lignes (intacte %d) | lignes nouvelles %d | lignes disparues %d | stderr=%d car."
              % (name, p.returncode, len(got), len(ref_lines), len(moved), len(gone), len(p.stderr)))
        for l in moved[:12]:
            print("    + " + l[:150])
        for l in gone[:6]:
            print("    - " + l[:150])


if __name__ == "__main__":
    main()
