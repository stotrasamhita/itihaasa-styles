#!/bin/bash
# usage: bash build.sh [job ...]      builds every proofread itihasa book, and Puja-vidhanam (vaidika), in this design, or only the jobs named; checks each; e.g. build.sh gita mbh04
# A book whose files have not changed since its last build is skipped; FORCE=1 builds it anyway.
# jobs: adhyatma gitapress tokunaga gita gitawords ratnakara mbh04 puja, and by name only valmiki (retired) and the other parvas mbh01 ... mbh18 (not proofread yet).
# Work files go to ~/.cache/itihaasa, so the repositories stay clean.
# ROOT=... builds from another copy of the repositories; PDFs land beside each master file (Mahabharata: in itihaasa-parvas/).
H="$(cd "$(dirname "$0")" && pwd)"; export H ROOT="${ROOT:-$(dirname "$H")}" W="${W:-$HOME/.cache/itihaasa${ROOT:+-root}}" max_print_line=10000; mkdir -p "$W"
ALL="puja ratnakara gitapress tokunaga adhyatma mbh04 gitawords gita"
one(){ j=$1; pre=""
  case $j in
    adhyatma) r=AdhyatmaRamayanam; m=AdhyatmaRamayanam-itihaasa;;   valmiki) r=ValmikiRamayanam-WikiSource; m=ValmikiRamayanam-itihaasa;;
    gitapress) r=ValmikiRamayanam-GitaPress; m=$r-itihaasa;;        tokunaga) r=ValmikiRamayanam-MuneoTokunaga; m=$r-itihaasa;;
    gita) r=gita; m=gita-itihaasa;;                                 gitawords) r=gita/words; m=gita-words-itihaasa;;
    ratnakara) r=RamayanaRatnakara; m=RamayanaRatnakara-itihaasa;;
    puja) r=puja-vidhanam; m=pujavidhanam-vaidika-ornate;;
    mbh??) r=Mahabharatam; m=Mahabharatam-itihaasa; pre="\\def\\Parva{$((10#${j#mbh}))}";;   *) echo "unknown job $j"; return;;
  esac
  n=$m; [ -n "$pre" ] && n=Mahabharatam-${j#mbh}-itihaasa
  d=$W/$j; mkdir -p "$d"; cd "$ROOT/$r" || return; s=$(date +%s); o="$ROOT/$r"; [ -n "$pre" ] && o="$o/itihaasa-parvas" && mkdir -p "$o"
  [ -f "$m.tex" ] || { echo "$n: skipped, $r has no $m.tex on the branch now checked out"; return; }
  [ $j = gitawords ] && python3 generate_index.py >/dev/null
  if [ -z "$FORCE" ] && [ -s "$o/$n.pdf" ] && [ -s "$d/inputs.md5" ] && md5sum -c --status "$d/inputs.md5" 2>/dev/null; then echo "$n: up to date"; return; fi
  rm -f "$d/inputs.md5"
  for i in 1 2 3 4 5; do old=$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)
    xelatex -recorder -no-pdf -interaction=nonstopmode -output-directory="$d" -jobname="$n" "$pre\\input{$m}" >/dev/null 2>&1
    [ "$old" = "$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)" ] && break; done
  xdvipdfmx -q -E -o "$d/$n.pdf" "$d/$n.xdv" 2>"$d/pdf.err"
  { python3 "$H/check.py" "$ROOT/$r" "$d/$n"; echo "   $i passes, $(( $(date +%s)-s )) s"; } > "$d/report.txt" 2>&1
  cat "$d/report.txt"; [ -s "$d/$n.pdf" ] && [ -s "$d/$n.xdv" ] || { echo "$n: NOT BUILT, see $d/$n.log"; return; }; cp "$d/$n.pdf" "$o/"
  # what this build read from the repositories, for the "up to date" test; not kept after a TeX error, so the next run tries again
  grep -q '^   errors 0 ' "$d/report.txt" && sed -n 's/^INPUT //p' "$d/$n.fls" | sed "s#^\([^/]\)#$ROOT/$r/\1#" | xargs -d '\n' realpath -e 2>/dev/null | grep -e "^$(realpath "$ROOT")/" -e "^$(realpath "$H")/" | sort -u | xargs -d '\n' md5sum > "$d/inputs.md5"; }
export -f one
printf '%s\n' ${@:-$ALL} | xargs -P "${JOBS:-9}" -I{} bash -c 'one {}'
