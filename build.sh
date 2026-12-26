#!/bin/bash
# usage: bash build.sh [job ...]      builds every itihasa book in this design, or only the jobs named; checks each; e.g. build.sh gita mbh04 adhyatma
# jobs: adhyatma valmiki gitapress tokunaga gita ratnakara mbh01 ... mbh18.    Work files go to ~/.cache/itihaasa, so the repositories stay clean.
# ROOT=... builds from another copy of the repositories; PDFs land beside each master file (Mahabharata: in itihaasa-parvas/).
H="$(cd "$(dirname "$0")" && pwd)"; export H ROOT="${ROOT:-$(dirname "$H")}" W=$HOME/.cache/itihaasa max_print_line=10000; mkdir -p "$W"
ALL="ratnakara gitapress valmiki tokunaga adhyatma gita $(printf 'mbh%s ' 12 03 01 13 07 05 06 08 14 02 09 04 16 11 10 18 15 17)"
one(){ j=$1; pre=""
  case $j in
    adhyatma) r=AdhyatmaRamayanam; m=AdhyatmaRamayanam-itihaasa;;   valmiki) r=ValmikiRamayanam; m=$r-itihaasa;;
    gitapress) r=ValmikiRamayanam-GitaPress; m=$r-itihaasa;;        tokunaga) r=ValmikiRamayanam-MuneoTokunaga; m=$r-itihaasa;;
    gita) r=gita; m=gita-itihaasa;;                                 ratnakara) r=RamayanaRatnakara; m=RamayanaRatnakara-itihaasa;;
    mbh??) r=Mahabharatam; m=Mahabharatam-itihaasa; pre="\\def\\Parva{$((10#${j#mbh}))}";;   *) echo "unknown job $j"; return;;
  esac
  n=$m; [ -n "$pre" ] && n=Mahabharatam-${j#mbh}-itihaasa
  d=$W/$j; mkdir -p "$d"; cd "$ROOT/$r" || return; s=$(date +%s)
  for i in 1 2 3 4 5; do old=$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)
    xelatex -no-pdf -interaction=nonstopmode -output-directory="$d" -jobname="$n" "$pre\\input{$m}" >/dev/null 2>&1
    [ "$old" = "$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)" ] && break; done
  xdvipdfmx -q -E -o "$d/$n.pdf" "$d/$n.xdv" 2>"$d/pdf.err"
  { python3 "$H/check.py" "$ROOT/$r" "$d/$n"; echo "   $i passes, $(( $(date +%s)-s )) s"; } > "$d/report.txt" 2>&1
  o="$ROOT/$r"; [ -n "$pre" ] && o="$o/itihaasa-parvas" && mkdir -p "$o"; [ -s "$d/$n.pdf" ] && cp "$d/$n.pdf" "$o/"; cat "$d/report.txt"; }
export -f one
printf '%s\n' ${@:-$ALL} | xargs -P "${JOBS:-9}" -I{} bash -c 'one {}'
