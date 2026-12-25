@echo off
rem Veille amont vLLM — lanceur du service planifie (siege po-2028:vllm).
rem Versionne ici pour la reproductibilite ; la tache planifiee pointe vers la copie
rem deployee hors depot : D:\vllm-data\bench\seat-po2028\veille\run_veille.cmd
rem (un instrument qui vit dans un worktree meurt avec lui). Apres chaque fusion,
rem redeployer le script depuis main puis comparer les empreintes :
rem   git show origin/main:myia_vllm/scripts/testing/voltron_upstream_watch.py
rem Aucune cle ici : le script lit la sienne par regex dans v2_service.env.
rem 2026-12-09 : le code de sortie du script est PROPAGE au planificateur
rem (endlocal & exit /b %RC%). Avant, une passe echouee (exit=1 dans run.log)
rem se lisait 0 dans LastTaskResult : 02:41Z et 05:41Z le 09/12, service muet.
setlocal
set PATH=C:\Program Files\GitHub CLI;%PATH%
cd /d D:\vllm-data\bench\seat-po2028\veille
rem Journal borne (revue po-2026) : au-dela de 1 Mio, run.log devient run.prev.log
rem (ecrase) — deux fichiers au plus, la passe en cours ne perd rien.
if exist run.log (for %%A in ("run.log") do if %%~zA GTR 1048576 move /y "run.log" "run.prev.log" >nul)
rem 2026-12-24 : 20 par passe (160/jour) ne suivait pas l'amont, retard >= 100 ; 80 = 640/jour.
"C:\Users\jsboi\AppData\Local\Programs\Python\Python313\python.exe" -I voltron_upstream_watch.py --max-items 80 >> run.log 2>&1
set RC=%ERRORLEVEL%
echo exit=%RC% >> run.log
endlocal & exit /b %RC%
