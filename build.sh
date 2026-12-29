#!/bin/bash
# usage: bash build.sh [job ...]      builds every proofread itihasa book, and Puja-vidhanam (vaidika), in this design, or only the jobs named; checks each; e.g. build.sh gita mbh04
# A book whose files have not changed since its last build is skipped; FORCE=1 builds it anyway.
# jobs: adhyatma gitapress tokunaga gita gitawords ratnakara mbh04 puja, and by name only mahodadhi, valmiki (retired) and the other parvas mbh01 ... mbh18 (not proofread yet).
# While it runs it prints what each job is doing: start, pages set so far (every 15 s; EVERY=n changes it), end of each pass, making the PDF, checking.
# Work files go to ~/.cache/itihaasa, so the repositories stay clean.
# ROOT=... builds from another copy of the repositories; PDFs land beside each master file (Mahabharata: in itihaasa-parvas/).
H="$(cd "$(dirname "$0")" && pwd)"; export H ROOT="${ROOT:-$(dirname "$H")}" W="${W:-$HOME/.cache/itihaasa${ROOT:+-root}}" max_print_line=10000; mkdir -p "$W"
ALL="puja ratnakara gitapress tokunaga adhyatma mbh04 gitawords gita"
say(){ printf '%s  %-10s %s\n' "$(date +%H:%M:%S)" "$j" "$*"; }
pages(){ grep -aoE '\[[0-9]+' "$d/pass.out" 2>/dev/null | wc -l | tr -d ' '; }
# a line every EVERY seconds while the pass runs ($1: pass, $2: pages in the pass before, $3: process id of xelatex)
watch_pass(){ t=0; while sleep 1; kill -0 "$3" 2>/dev/null; do t=$((t+1)); [ $((t % ${EVERY:-15})) = 0 ] && say "pass $1: page $(pages)${2:+ of about $2}, $t s"; done; }
one(){ j=$1; pre=""
  x=; trap '[ -n "$x" ] && kill $x 2>/dev/null; exit 130' INT TERM   # Ctrl-C also stops xelatex
  case $j in
    adhyatma) r=AdhyatmaRamayanam; m=AdhyatmaRamayanam-itihaasa;;   valmiki) r=ValmikiRamayanam-WikiSource; m=ValmikiRamayanam-itihaasa;;
    gitapress) r=ValmikiRamayanam-GitaPress; m=$r-itihaasa;;        tokunaga) r=ValmikiRamayanam-MuneoTokunaga; m=$r-itihaasa;;
    gita) r=gita; m=gita-itihaasa;;                                 gitawords) r=gita/words; m=gita-words-itihaasa;;
    ratnakara) r=RamayanaRatnakara; m=RamayanaRatnakara-itihaasa;;
    puja) r=puja-vidhanam; m=pujavidhanam-vaidika-ornate;;
    mahodadhi) r=stotra-sangrahah; m=stotramahodadhi-itihaasa;;
    mbh??) r=Mahabharatam; m=Mahabharatam-itihaasa; pre="\\def\\Parva{$((10#${j#mbh}))}";;   *) echo "unknown job $j"; return;;
  esac
  n=$m; [ -n "$pre" ] && n=Mahabharatam-${j#mbh}-itihaasa
  d=$W/$j; mkdir -p "$d"; cd "$ROOT/$r" || return; s=$(date +%s); o="$ROOT/$r"; [ -n "$pre" ] && o="$o/itihaasa-parvas" && mkdir -p "$o"
  [ -f "$m.tex" ] || { echo "$n: skipped, $r has no $m.tex on the branch now checked out"; return; }
  [ $j = gitawords ] && python3 generate_index.py >/dev/null
  if [ -z "$FORCE" ] && [ -s "$o/$n.pdf" ] && [ -s "$d/inputs.md5" ] && md5sum -c --status "$d/inputs.md5" 2>/dev/null; then echo "$n: up to date"; return; fi
  rm -f "$d/inputs.md5"; say "started: $n (2 to 5 passes)"; np=""
  for i in 1 2 3 4 5; do old=$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)
    xelatex -recorder -no-pdf -interaction=nonstopmode -output-directory="$d" -jobname="$n" "$pre\\input{$m}" >"$d/pass.out" 2>&1 </dev/null & x=$!; p0=$(date +%s)
    watch_pass $i "$np" $x; wait $x; x=; np=$(pages); say "pass $i done: $np pages, $(( $(date +%s)-p0 )) s"
    [ "$old" = "$(cat "$d/$n.aux" "$d/$n.toc" "$d/$n.out" 2>/dev/null | md5sum)" ] && break; done
  say "making the PDF"; xdvipdfmx -q -E -o "$d/$n.pdf" "$d/$n.xdv" 2>"$d/pdf.err"
  say "checking"; { python3 "$H/check.py" "$ROOT/$r" "$d/$n"; echo "   $i passes, $(( $(date +%s)-s )) s"; } > "$d/report.txt" 2>&1
  cat "$d/report.txt"; [ -s "$d/$n.pdf" ] && [ -s "$d/$n.xdv" ] || { echo "$n: NOT BUILT, see $d/$n.log"; return; }; cp "$d/$n.pdf" "$o/"; say "finished: $o/$n.pdf"
  # what this build read from the repositories, for the "up to date" test; not kept after a TeX error, so the next run tries again
  grep -q '^   errors 0 ' "$d/report.txt" && sed -n 's/^INPUT //p' "$d/$n.fls" | sed "s#^\([^/]\)#$ROOT/$r/\1#" | xargs -d '\n' realpath -e 2>/dev/null | grep -e "^$(realpath "$ROOT")/" -e "^$(realpath "$H")/" | sort -u | xargs -d '\n' md5sum > "$d/inputs.md5"; }
export -f one say pages watch_pass
echo "jobs: ${*:-$ALL}  (work files and logs in $W)"
printf '%s\n' ${@:-$ALL} | xargs -P "${JOBS:-9}" -I{} bash -c 'one {}'
echo "$(date +%H:%M:%S)  all done"
