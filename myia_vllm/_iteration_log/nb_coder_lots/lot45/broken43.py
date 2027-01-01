"""Preuve que chaque controle de seconde route est ACTIF : pour chaque demonstration, une copie de l'amorce ou UNE
route est volontairement faussee doit s'arreter sur InvalidOperationException (et l'amorce intacte doit passer).

Usage : python -I broken43.py <amorce.csx> <nom>=<ancien texte>||<nouveau texte> [...]     (un mutated par demonstration)
Ecrit <amorce>_broken_<nom>.csx, .out et .err a cote de l'amorce, puis un compte rendu sur stdout.
Chaque <ancien texte> doit se trouver exactement une fois dans l'amorce.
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


def main():
    amorce = pathlib.Path(sys.argv[1])
    text = amorce.read_text(encoding="utf-8")
    base = amorce.name[:-4]
    ok_all = True
    for spec in sys.argv[2:]:
        name, _, mutation = spec.partition("=")
        old, sep, new = mutation.partition("||")
        if not sep or not name:
            raise SystemExit("mutation mal formee : %r" % spec)
        n = text.count(old)
        if n != 1:
            print("REFUS %s : le texte a fausser se trouve %d fois (attendu 1) : %r" % (name, n, old[:70]))
            ok_all = False
            continue
        bro = amorce.with_name("%s_broken_%s.csx" % (base, name))
        bro.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
        p = run(bro)
        bro.with_name("%s_broken_%s.out" % (base, name)).write_text(p.stdout, encoding="utf-8", newline="\n")
        bro.with_name("%s_broken_%s.err" % (base, name)).write_text(p.stderr, encoding="utf-8", newline="\n")
        exc = [l.strip() for l in p.stderr.splitlines() if "Exception" in l]
        out_lines = [l for l in p.stdout.replace("\r\n", "\n").split("\n") if l.strip()]
        good = p.returncode != 0 and any("InvalidOperationException" in l for l in exc)
        ok_all = ok_all and good
        msg = exc[0][:150] if exc else "<aucune exception dans stderr>"
        print("%s | %s | rc=%d | %d lignes avant l'arret | %s"
              % ("ACTIF   " if good else "INERTE !!", bro.name, p.returncode, len(out_lines), msg))
    p = run(amorce)
    good = p.returncode == 0 and not p.stderr.strip()
    ok_all = ok_all and good
    print("%s | amorce intacte %s | rc=%d | stderr=%d car." % (" PASSE  " if good else "ECHEC !!", amorce.name, p.returncode, len(p.stderr)))
    print("verdict : %s" % ("toutes les mutations arretees par un controle actif" if ok_all else "A CORRIGER"))


if __name__ == "__main__":
    main()
