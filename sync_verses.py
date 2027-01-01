#!/usr/bin/env python3
"""Keep the verses of a stotra repository the same as in the full texts they come from.

usage, in the stotra repository:  python3 ../itihaasa-styles/sync_verses.py [--write] [--sources ..] [file.tex ...]

--sources is the folder that holds the full texts (by default the one beside this repository). Without --write the
differences are only shown. --names prints the full texts that are needed.

The stotra repository holds three small files:
  source-files.tsv       which files take their verses from which full text (files, a pattern; source, or - for none).
                         The first pattern that fits is used. A third column gives the kanda, for files whose
                         numbers are only sarga-verse (%1-44), as in the Adhyatma-Ramayana.
  source-exceptions.tsv  the verses that differ on purpose (file; verse, or *; reason). They are left alone.
  source-commit.txt      the state of each full text the verses were last copied from. Written here.

A verse is found by its number: %kanda-sarga-verse after it, with ab or cd for a half, or the printed number of an
\\anno...shloka. A prose passage is one line with its number, bare or in \\gadyam{}. A verse made of the second half
of one and the first half of the next is found by the first number.
Only the words of the verse are compared and copied: titles, colophons, notes, \\footnotemark, \\hspace, a number
printed in the line (॥९५॥) and the zero-width marks stay as they are.

Three things are only reported, never written, since they need an eye:
  another verse?   the text under that number is quite different, so the number may be wrong
  other lines      the verse is parted into lines differently
  by hand          the word that changed carries a footnote or another such mark

Exit code: 0 all the same, 3 something is left to do, 1 the script could not run."""
import re
import subprocess
import sys
from difflib import SequenceMatcher
from pathlib import Path

here = Path.cwd()
NUMBERED = re.compile(r'\{(.*)\}\s*%\s*(\d+(?:-\d+){1,2})(ab|cd)?\b.*$')
ANNOTATED = re.compile(r'\{(.*)\}\{([०-९]+-[०-९]+-[०-९]+)\}\s*(?:%.*)?$')
PLAIN = re.compile(r'\{(?!॥)(.*)\}\s*(?:%.*)?$')  # not the closing line, {॥इति ...॥}
PROSE = re.compile(r'(?:\\gadyam\{)?((?!\\(?!hspace)|[{}%]).*?)\}?\s*%\s*(\d+-\d+-\d+)\s*$')  # one passage on one line
MARK = re.compile(r'\\footnotemark(?:\[[^\]]*\])?(?:\{\})?|\\hspace\*?\{[^}]*\}|॥[०-९]+॥')
DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
KANDAS = 'Bala', 'Ayodhya', 'Aranya', 'Kishkindha', 'Sundara', 'Yuddha', 'Uttara'
LIKE = 0.6  # below this the two are taken for different verses


def bare(t):
    return re.sub('[\u200c\u200d]', '', MARK.sub('', t))


def alike(ours, want):
    return SequenceMatcher(None, bare(''.join(ours)), ''.join(want), autojunk=False).ratio()


def verses(lines, kanda=''):
    """(number, half, [(line number, text)]) of each numbered verse; kanda completes a number that has only sarga-verse"""
    at, numbers = [], []
    for n, l in enumerate(lines + ['']):
        m = ANNOTATED.match(l) or NUMBERED.match(l) or PLAIN.match(l)
        if m:
            at.append((n, m[1]))
            if m.re is not PLAIN: numbers.append((m[2].translate(DIGITS), m[3] if m.re is NUMBERED else None, len(at)))
            continue
        # the lines have ended: with one number, wherever it stands, they are one verse; with more, each ends at its number
        start = 0
        for k, half, end in numbers:
            if len(numbers) == 1: end = len(at)
            yield (f'{kanda}-{k}' if kanda and k.count('-') == 1 else k), half, at[start:end]
            start = end
        at, numbers = [], []
        m = PROSE.match(l)
        if m: yield m[2], None, [(n, m[1])]


def copied(ours, want):
    """want, with the marks of ours; None if a word that carries a mark has changed"""
    a, b = ours.split(' '), want.split(' ')
    out = []
    for op, i, j, k, l in SequenceMatcher(None, [bare(w) for w in a], b, autojunk=False).get_opcodes():
        if op == 'equal': out += a[i:j]
        elif any(MARK.search(w) for w in a[i:j]): return None
        else: out += b[k:l]
    return ' '.join(out)


def table(name):
    f = here / name
    return [r.split('\t') for r in f.read_text(encoding='utf-8').splitlines()[1:] if r.strip()] if f.exists() else []


def read_source(folder):
    master = {}
    # one file a sarga, with the whole number in it; or one file a kanda, with sarga-verse
    files = [(f, '') for f in sorted(folder.glob('TeX/*/*.tex'))] or [
        (folder / 'TeX' / f'{name}Kanda.tex', n) for n, name in enumerate(KANDAS, 1)]
    for f, kanda in files:
        for k, _, at in verses(f.read_text(encoding='utf-8').splitlines(), kanda):
            if k in master: sys.exit(f'{k} stands twice in {folder}')
            master[k] = [bare(t) for _, t in at]
    if not master: sys.exit(f'no verses in {folder}')
    return master


def main():
    args = sys.argv[1:]
    write = '--write' in args and not args.remove('--write')
    sources = here.parent
    if '--sources' in args:
        i = args.index('--sources'); sources = Path(args[i + 1]).resolve(); del args[i:i + 2]
    patterns = [(r[0], r[1], r[2] if len(r) > 2 else '') for r in table('source-files.tsv')]
    if not patterns: sys.exit('no source-files.tsv here')
    names = sorted({s for _, s, _ in patterns if s != '-'})
    if '--names' in args: print('\n'.join(names)); return 0
    masters = {s: read_source(sources / s) for s in names}
    exceptions = {(r[0], r[1]): False for r in table('source-exceptions.tsv')}

    listed = {}
    for pattern, s, kanda in patterns:
        found = sorted(f for f in here.glob(pattern) if f.suffix == '.tex')
        if not found: sys.exit(f'source-files.tsv: nothing fits {pattern}')
        for f in found: listed.setdefault(f, (s, kanda))
    if args:
        files = [Path(a).resolve() for a in args]
        for f in files:
            if f not in listed: sys.exit(f'{f} is not in source-files.tsv')
    else:
        files = sorted(listed)
        for f in sorted(here.rglob('*.tex')):
            if f not in listed and any(k.count('-') == 2 for k, _, _ in verses(f.read_text(encoding='utf-8', errors='replace').splitlines())):
                print(f'{f.relative_to(here)}: numbered verses, but not in source-files.tsv')

    seen = excepted = lines_changed = todo = 0
    for f in files:
        s, kanda = listed[f]
        if s == '-': continue
        master, name = masters[s], str(f.relative_to(here))
        if (name, '*') in exceptions: exceptions[name, '*'] = True; continue
        lines = f.read_text(encoding='utf-8').split('\n'); changed = 0
        for k, half, at in verses(lines, kanda):
            seen += 1
            ours = [t for _, t in at]
            want = master.get(k)
            if want and half: want = want[:1] if half == 'ab' else want[1:]
            elif want and alike(ours, want) < LIKE:
                sarga, verse = k.rsplit('-', 1)
                across = want[1:] + master.get(f'{sarga}-{int(verse) + 1}', [])[:1]
                if len(across) == len(ours) and alike(ours, across) >= LIKE: want = across
            if want and [bare(t) for t in ours] == want: continue
            if (name, k) in exceptions: exceptions[name, k] = True; excepted += 1; continue
            place = f'{name}:{at[-1][0] + 1} {k}{half or ""}'
            problem = None
            if not want: problem = 'no such verse in the source'
            elif alike(ours, want) < LIKE: problem = 'another verse?'
            elif len(want) != len(ours): problem = 'other lines'
            if problem:
                todo += 1; print(f'{place}  {problem}\n   here   {" / ".join(ours)}\n   source {" / ".join(want or [])}'); continue
            for (n, t), w in zip(at, want):
                if bare(t) == w: continue
                new = copied(t, w)
                print(f'{place}{"  by hand" if new is None else ""}\n   here   {t}\n   source {w}')
                if new is None or not write: todo += 1; continue
                lines[n] = lines[n].replace(t, new, 1); changed += 1
        if changed: f.write_text('\n'.join(lines), encoding='utf-8'); lines_changed += changed
    if not args:
        for (file, verse), used in exceptions.items():
            if not used: print(f'source-exceptions.tsv: {file} {verse} is not needed any more')
    record = here / 'source-commit.txt'
    if write and (lines_changed or not record.exists()):
        git = lambda s, *a: subprocess.run(['git', '-C', str(sources / s), *a], capture_output=True, text=True, check=True).stdout.strip()
        if any(git(s, 'status', '--porcelain', 'TeX') for s in names): print('a source has uncommitted changes: source-commit.txt not written')
        else: record.write_text(''.join(git(s, 'log', '-1', f'--format={s} %H %cs') + '\n' for s in names), encoding='utf-8')
    print(f'{seen} verses, {excepted} excepted, {lines_changed} lines copied, {todo} left to do')
    return 3 if todo else 0


if __name__ == '__main__':
    sys.exit(main())
