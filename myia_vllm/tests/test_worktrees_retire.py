"""Test du retrait de worktrees avec preuve (cas mesure le 02/01/2027 : 54 retires, 37,70 Gio rendus)."""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

CHEMIN = Path(__file__).resolve().parents[1] / "scripts" / "testing" / "worktrees_retire.py"
spec = importlib.util.spec_from_file_location("worktrees_retire", CHEMIN)
mod = importlib.util.module_from_spec(spec)
sys.modules["worktrees_retire"] = mod
spec.loader.exec_module(mod)

IDENTITE = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *IDENTITE, *args], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def depot_avec_worktree(tmp_path: Path) -> tuple[Path, Path, dict]:
    """Un depot, son origine nue, un worktree propre dont la tete est sur origin/main."""
    origin, repo = tmp_path / "origin.git", tmp_path / "repo"
    subprocess.run(["git", "init", "--bare", "-q", str(origin)], check=True)
    git(tmp_path, "clone", "-q", str(origin), str(repo))
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    git(repo, "add", "a.txt")
    git(repo, "commit", "-q", "-m", "un commit")
    git(repo, "push", "-q", "origin", "HEAD:main")
    git(repo, "fetch", "-q", "origin")
    wt = tmp_path / "wt"
    git(repo, "worktree", "add", "-q", "-b", "side", str(wt))
    tete = git(repo, "rev-parse", "HEAD").strip()
    candidat = {"path": str(wt), "branch": "side", "head": tete, "files_present": 1}
    return repo, wt, candidat


def lignes(journal: Path) -> list[dict]:
    return [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_harmless_reconnait_les_caches_regenerables():
    ok, mauvais = mod.harmless(["__pycache__/x.pyc", ".pytest_cache/v/cache/nodeids", "a/b.ipynb_checkpoints"])
    assert ok and not mauvais
    ok, mauvais = mod.harmless(["__pycache__/x.pyc", "sorties/garde"])
    assert not ok and mauvais == ["sorties/garde"]


def test_aucune_jonction_dans_un_dossier_ordinaire(tmp_path: Path):
    (tmp_path / "d" / "e").mkdir(parents=True)
    (tmp_path / "d" / "f.txt").write_text("x", encoding="utf-8")
    assert mod.junctions(str(tmp_path)) == []


def test_dry_ecrit_la_preuve_sans_retirer(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    assert mod.main(["remove", str(plan), str(repo), str(journal), "--dry"]) == 0
    ecrit = lignes(journal)
    assert [e["verdict"] for e in ecrit] == ["preuve ecrite ; retrait", "dry : preuve ecrite, retrait non execute"]
    assert ecrit[0]["dirty"] == [] and ecrit[0]["junctions"] == [] and ecrit[0]["remotes"]
    assert wt.is_dir()  # rien n'a bouge


def test_un_worktree_sale_est_refuse_et_la_preuve_est_ecrite(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    (wt / "brouillon.txt").write_text("a garder", encoding="utf-8")
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    assert mod.main(["remove", str(plan), str(repo), str(journal)]) == 0
    ecrit = lignes(journal)
    assert len(ecrit) == 1
    assert ecrit[0]["verdict"].startswith("REFUSE : modifications ou fichiers non suivis")
    assert wt.is_dir() and (wt / "brouillon.txt").read_text(encoding="utf-8") == "a garder"


def test_un_worktree_propre_est_retire_apres_sa_preuve(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    assert mod.main(["remove", str(plan), str(repo), str(journal)]) == 0
    ecrit = lignes(journal)
    assert [e["verdict"].split(" (")[0] for e in ecrit] == ["preuve ecrite ; retrait", "retire"]
    assert ecrit[-1]["gone"] is True
    assert not wt.exists()
    # la branche et son commit restent
    assert git(repo, "branch", "--list", "side").strip() == "side"


def test_un_prefixe_garde_est_refuse(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    assert mod.main(["remove", str(plan), str(repo), str(journal), "--keep-prefix", str(tmp_path / "wt")]) == 0
    assert lignes(journal)[0]["verdict"].endswith("worktree garde (keep-prefix ou harnais)")
    assert wt.is_dir()


def test_allow_dirty_sans_preserve_dir_est_refuse(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    assert mod.main(["remove", str(plan), str(repo), str(journal), "--allow-dirty", str(wt)]) == 2
    assert wt.is_dir()


def test_audit_note_le_worktree_propre_comme_candidat(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    sortie = tmp_path / "audit.jsonl"
    assert mod.main(["audit", str(repo), str(sortie)]) == 0
    ecrit = lignes(sortie)
    assert len(ecrit) == 1  # le clone principal n'est pas audite
    assert ecrit[0]["verdict"] == "CANDIDAT-SUR-MAIN"
    assert ecrit[0]["on_origin_main"] is True and ecrit[0]["junction_count"] == 0


def test_une_jonction_interdit_le_retrait(tmp_path: Path):
    if sys.platform != "win32":
        return
    import _winapi

    repo, wt, candidat = depot_avec_worktree(tmp_path)
    cible = tmp_path / "ailleurs"
    cible.mkdir()
    _winapi.CreateJunction(str(cible), str(wt / "jonction"))
    try:
        plan, journal = tmp_path / "c.json", tmp_path / "j.out"
        plan.write_text(json.dumps([candidat]), encoding="utf-8")
        assert mod.main(["remove", str(plan), str(repo), str(journal)]) == 0
        ecrit = lignes(journal)
        assert ecrit[0]["verdict"].startswith("REFUSE :")
        assert "jonctions ou liens a l'interieur" in ecrit[0]["verdict"]
        assert wt.is_dir() and cible.is_dir()
    finally:
        os.rmdir(str(wt / "jonction"))  # retire le lien, jamais sa cible


def test_une_tete_hors_origin_est_refusee_puis_preservee_par_paquet(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    (wt / "local.txt").write_text("non pousse\n", encoding="utf-8")
    git(wt, "add", "local.txt")
    git(wt, "commit", "-q", "-m", "commit local")
    candidat["head"] = git(repo, "rev-parse", "side").strip()
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    # sans --bundle-dir, une tete sur aucune branche distante reste refusee
    assert mod.main(["remove", str(plan), str(repo), str(journal)]) == 0
    assert lignes(journal)[0]["verdict"].startswith("REFUSE : tete absente des branches distantes")
    assert wt.is_dir()
    # avec --bundle-dir : paquet verifie et empreinte avant le geste, puis retrait
    journal2, paquets = tmp_path / "j2.out", tmp_path / "paquets"
    assert mod.main(["remove", str(plan), str(repo), str(journal2), "--bundle-dir", str(paquets)]) == 0
    ecrit = lignes(journal2)
    assert [e["verdict"].split(" (")[0] for e in ecrit] == ["preuve ecrite ; retrait", "retire"]
    paquet = ecrit[0]["bundle"]
    assert "error" not in paquet and len(paquet["sha256"]) == 64 and paquet["bytes"] > 0
    assert Path(paquet["path"]).is_file() and paquet["range"].startswith("origin/main..")
    # le commit local tient dans le paquet seul ; le ref prive du paquet a ete retire
    assert git(repo, "bundle", "verify", paquet["path"]).strip() != ""
    assert candidat["head"] in git(repo, "bundle", "list-heads", paquet["path"])
    assert git(repo, "for-each-ref", "refs/vllm-lane/").strip() == ""
    assert not wt.exists()


def test_allow_kept_ne_leve_que_la_garde_demandee(tmp_path: Path):
    repo, wt, candidat = depot_avec_worktree(tmp_path)
    plan, journal = tmp_path / "c.json", tmp_path / "j.out"
    plan.write_text(json.dumps([candidat]), encoding="utf-8")
    args = ["remove", str(plan), str(repo), str(journal), "--keep-prefix", str(tmp_path / "wt")]
    assert mod.main(args) == 0
    assert lignes(journal)[0]["verdict"].endswith("worktree garde (keep-prefix ou harnais)")
    assert wt.is_dir()
    # --allow-kept ne dispense d'aucune autre preuve : un arbre sale reste refuse
    (wt / "brouillon.txt").write_text("a garder", encoding="utf-8")
    assert mod.main(args + ["--allow-kept", str(wt)]) == 0
    assert lignes(journal)[1]["verdict"].startswith("REFUSE : modifications ou fichiers non suivis")
    assert wt.is_dir() and (wt / "brouillon.txt").is_file()
    os.remove(str(wt / "brouillon.txt"))
    assert mod.main(args + ["--allow-kept", str(wt)]) == 0
    ecrit = lignes(journal)
    assert len(ecrit) == 4 and ecrit[2]["operator_allowed"] == "keep-prefix ou harnais"
    assert ecrit[3]["gone"] is True and not wt.exists()
