#!/usr/bin/env bash
# Recherche de revendication sur les cinq noms de fichiers C# du lot 41 (lecture seule).
set -u
GH="bash d:/roo-extensions/scripts/github/gh-as.sh jsboige"
for n in \
  "ANALYSE-14-Euler-Navier-Stokes-CSharp.ipynb" \
  "LANGLANDS-09-bsd-complete-varietes-abeliennes-CSharp.ipynb" \
  "QC-Py-Cloud-09-OptionWheel-CSharp.ipynb" \
  "Video-02-6-Video-Architecture-Licensing-CSharp.ipynb" \
  "Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb" ; do
  echo "=== $n"
  $GH api -X GET search/issues -f q="repo:jsboige/CoursIA ${n} in:body,comments,title" \
      -f per_page=20 --jq '.items[] | "\(.number)\t\(.state)\t\(.pull_request != null | if . then "PR" else "issue" end)\t\(.title)"' 2>&1 | head -8
  echo "--- (fin)"
done
