#!/usr/bin/env python3
"""usage: check.py <book folder> <path to the built job, without extension>      (run by build.sh)
Replays the source files and compares the last verse number of every section with what was printed; reports TeX errors, missing
letters, lines too wide for the page, headings or speaker lines stranded at the foot of a page, and links that miss their page."""
import re, subprocess, sys, os, collections, pypdf
R, J = sys.argv[1:3]; os.chdir(R)
log = open(J + '.log', encoding='utf8', errors='replace').read()
# --- what the sources say.  Tokens in order; a section opener closes the one before it.
TOK = re.compile(r'\\(twolineshloka|threelineshloka|\w*shloka)(\*?)(?=[\s{])|\\(resetShloka|sect|chapt|chapter|newcommand)\b(?=[\s{\\*]|$)|\\addtocounter\{shlokacount\}\{(\d+)\}|\\(?:refstepcounter|stepcounter)\{shlokacount\}')
ALONE = re.compile(r'\s*(?:[^\s\xa0॥]+[\s\xa0]+){0,3}[^\s\xa0॥]*(?:वाच|ऊचुः|ऊचु|ऊचतुः)[\s\xa0।॥:-]*')
want, n, opened, src, speakers, verses, unnumbered = [], 0, False, set(), 0, 0, 0
def section():
    global n, opened
    if opened: want.append(n)
    n, opened = 0, True
for line in re.findall(r'^(MSECT|FILE.*)$', log, flags=re.M):
    if line == 'MSECT': section(); continue
    s, f = re.match(r'FILE(\[s\])? (.*)', line).groups(); f = f if os.path.exists(f) and not os.path.isdir(f) else f + '.tex'; src.add(f)
    t = re.sub(r'(?<!\\)%.*', '', open(f, encoding='utf8').read()); t = re.sub(r'\\newcommand\{\\\w+\}(\[\d\])?\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}', '', t)
    for m in TOK.finditer(t):
        a, star, b, add = m.groups()
        if a:
            if star: continue
            if a == 'fourlineshloka': unnumbered += 1; continue   # this macro of shloka.sty prints no number
            if '04-' not in f and 'Mahabharatam' in R:
                g = [x for x in re.findall(r'\{([^{}]*)\}', re.match(r'(?:\s*\{[^{}]*\})*', t[m.end():])[0]) if x.strip()]
                if len(g) == 1 and ALONE.fullmatch(g[0]): speakers += 1; continue
            n += 1; verses += 1
        elif add: n += int(add); verses += int(add)
        elif b is None: n += 1; verses += 1
        elif b == 'resetShloka': n = 0
        elif b in ('sect', 'chapter') or (b == 'chapt' and s): section()
if opened: want.append(n)
got = [int(x) for x in re.findall(r'^COUNT (\d+)', log, flags=re.M)]
diff = [(i + 1, a, b) for i, (a, b) in enumerate(zip(got, want)) if a != b]
pages = subprocess.run(['pdftotext', '-layout', J + '.pdf', '-'], capture_output=True, text=True).stdout.split('\f')[:-1]
wide = sorted((float(x) for x in re.findall(r'Overfull \\hbox \(([\d.]+)pt', log)), reverse=True)
errs = re.findall(r'^! .*(?:\n.*){0,2}', log, flags=re.M); miss = collections.Counter(re.findall(r'Missing character: There is no (\S+)', log))
print(f"{os.path.basename(J)}: {len(pages)} pages, {os.path.getsize(J+'.pdf')/1e6:.0f} MB | {len(got)} sections, {verses} verses, last numbers", 'OK' if got == want else f'MISMATCH got {len(got)} want {len(want)} {diff[:6]}',
      f'| speakers moved out of verses {log.count(chr(10)+"SPEAKER")} | prose wrapped {log.count(chr(10)+"WRAPPED")} | unnumbered by \\fourlineshloka {unnumbered} | closing lines {log.count(chr(10)+"COLOPHON")}')
print(f'   errors {len(errs)} | missing letters {dict(miss)} | wide lines {len(wide)}, off the page (>22pt) {sum(x > 22 for x in wide)} {wide[:5]}')
for e in errs[:4]: print('     ', e.replace('\n', ' / ')[:300])
stranded = []
for i, x in enumerate(pages, 1):
    l = [y.strip() for y in x.split('\n') if y.strip()]
    if len(l) > 4 and re.search(r'(उवाच|वाच|ऊचुः|ऊचतुः|सर्गः|ध्यायः(\s*[०-९]+)?)$', l[-2]) and '॥' not in l[-2] and '।' not in l[-2]: stranded.append((i, l[-2][:40]))
r = pypdf.PdfReader(J + '.pdf'); D = r.named_destinations
sect = [int(x) for x in re.findall(r'^SECT (\d+)', log, flags=re.M)]
T = [r.get_destination_page_number(v) + 1 for k, v in D.items() if re.fullmatch(r's:\w+:\d+', k)]
def norm(s): return re.sub(r'[^\u0900-\u0963\u0970-\u097f]', '', s)
def flat(o):
    for x in o: yield from flat(x) if isinstance(x, list) else [x]
off, undef = [], len(re.findall(r'Hyper reference.*undefined|name\{.*has been referenced but', log))
for x in flat(r.outline):
    p = r.get_destination_page_number(x)
    if x.title == 'अनुक्रमणिका': continue
    if p is None: off.append(('no page', x.title[:30])); continue
    body = pages[p].lstrip().split('\n', 1)[-1] if p < len(pages) else ''   # without the running head
    if norm(x.title)[:12] not in norm(pages[p] if p < 6 else body): off.append((p + 1, x.title[:30]))
print(f'   stranded {stranded[:5]} | link targets {len(T)} of {len(sect)} sections, bookmarks off their heading {len(off)} {off[:3]} | undefined links {undef}')
links, lost = 0, collections.Counter()
for p in r.pages:
    for x in p.get('/Annots') or []:
        x = x.get_object(); d = x.get('/Dest') or (x['/A'].get('/D') if '/A' in x and x['/A'].get('/S') == '/GoTo' else None)
        if d is None: continue
        links += 1; d = d.decode() if isinstance(d, bytes) else d
        if isinstance(d, str) and d not in D: lost[str(d)] += 1
print(f'   links {links}, leading nowhere {sum(lost.values())} {list(lost)[:4]}')
# --- every line of the sources must be found in the PDF
body = '\n'.join(pages); lines = {norm(x) for x in re.split(r'[\n।॥]', body)}; whole = None; gone = []; total = 0
for f in sorted(src):
    t = re.sub(r'(?<!\\)%.*', '', open(f, encoding='utf8').read()); t = re.sub(r'\\(?:part|src|tags|vakta|shrota|notes|textlink|translink|chapt|sect|chapter)\b(\{[^{}]*\})+', '', t)
    for x in re.split(r'[\n।॥]|\\\\|\\[A-Za-z]+\*?|[{}]', t):
        k = norm(x)
        if len(k) < 6: continue
        total += 1
        if k in lines: continue
        whole = whole or norm(body)
        if k not in whole: gone.append((f.split('/')[-1], x.strip()[:60]))
print(f'   source lines {total}, not found in the PDF {len(gone)} {gone[:4]}')
if os.path.exists('ramayana-ratnakara-mulam.tex'):
    g = lambda f, c: {re.sub(r'\.tex$', '', x) for x in re.findall(r'^[^%\n]*\\' + c + r'\{([^}]+)\}', open(f, encoding='utf8').read(), flags=re.M) if 'frontmatter' not in x}
    a, b = g('ramayana-ratnakara-mulam.tex', 'input'), g('RamayanaRatnakara-itihaasa.tex', 'inputbook'); print('   files as in the book\'s own master:', a == b, sorted(a ^ b)[:5])
