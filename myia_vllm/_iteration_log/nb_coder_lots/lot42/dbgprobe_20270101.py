"""Sonde mesuree : System.Diagnostics.Debug.Assert est-il actif hors build de debogage ?

Ecrit un petit script C# dans le dossier de scratch du lot 42, le lance sous
dotnet-script (meme PATH que proof42.py) et rend stdout / stderr / code de retour.
Lecture seule ailleurs ; rien sur le tapis.
"""
import io
import os
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
CSX = HERE / "dbgprobe.csx"
DOTNET_SCRIPT = pathlib.Path("C:/Users/MYIA/.dotnet/tools/dotnet-script.exe")

CSX.write_text(
    "using System.Diagnostics;\n"
    "#if DEBUG\n"
    'Console.WriteLine("DEBUG defini");\n'
    "#else\n"
    'Console.WriteLine("DEBUG non defini");\n'
    "#endif\n"
    'Debug.Assert(false, "cet Assert faux doit interrompre le script si Debug.Assert est actif");\n'
    'Console.WriteLine("apres un Debug.Assert(false) : le script a continue");\n',
    encoding="utf-8",
)

env = dict(os.environ)
env["PATH"] = env.get("PATH", "") + ";C:/Program Files/dotnet;C:/Users/MYIA/.dotnet/tools"
p = subprocess.run([str(DOTNET_SCRIPT), str(CSX)], capture_output=True, text=True,
                   encoding="utf-8", errors="replace", env=env)
out = io.open(HERE / "dbgprobe.out", "w", encoding="utf-8", newline="\n")
out.write("rc=%s\n--- stdout ---\n%s\n--- stderr ---\n%s\n" % (p.returncode, p.stdout, p.stderr))
out.close()
print("rc=%s | stdout=%d car. | stderr=%d car. | rapport : %s"
      % (p.returncode, len(p.stdout), len(p.stderr), str(HERE / "dbgprobe.out")))
