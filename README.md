# stotra-utils

What the StotraSamhita repositories share (called `itihaasa-styles` until 2027-01-01): the ornate Kindle Scribe design of the itihāsa books, and the scripts that [bring corrections from the review site into the texts](#corrections-from-the-review-site) and [copy verses from the full texts into the stotra books](#verses-taken-from-the-full-texts).

For the design, keep this folder beside the book repositories: each master loads it with

```tex
\documentclass[oneside,12pt]{book}
\usepackage{../stotra-utils/itihaasa}
```

`itihaasa.sty` draws the title pages, headings, colophons, indexes, heads and feet. Verses are always set by the book's own `shloka.sty`, unmodified.

`puja-dress.sty` gives the same look to `puja-vidhanam`. It changes only the title pages, headings, contents, heads and feet; load it after that book's `preamble.tex`.

`compact-headings.sty` gives routine books a one-line maroon heading with a gold leaf on each side, sets small headings (`\dnsub`) in Adishila Bold, and changes nothing else; load it after the book's preamble. With the option `[plaintitles]` it changes only the small headings, as in the separate stotra PDFs. The `shloka*.tex` masters of `stotra-sangrahah` use it when this folder is beside theirs.

Titles and headings are set in Adishila Heavy, small headings in Adishila Bold ([free to use and to embed in PDFs](https://adishila.com/font-license/); not included here). Without that font they fall back to Sanskrit 2003, thickened.

| Book | Master file | Build job |
|---|---|---|
| Adhyātma Rāmāyaṇa | `AdhyatmaRamayanam/AdhyatmaRamayanam-itihaasa.tex` | `adhyatma` |
| Vālmīki, Wikisource text (retired; built only by name) | `ValmikiRamayanam-WikiSource/ValmikiRamayanam-itihaasa.tex` | `valmiki` |
| Vālmīki, Gita Press | `ValmikiRamayanam-GitaPress/ValmikiRamayanam-GitaPress-itihaasa.tex` | `gitapress` |
| Vālmīki, Baroda edition (Tokunaga) | `ValmikiRamayanam-MuneoTokunaga/ValmikiRamayanam-MuneoTokunaga-itihaasa.tex` | `tokunaga` |
| Bhagavadgītā | `gita/gita-itihaasa.tex` | `gita` |
| Bhagavadgītā with padaccheda, and indexes of verses and words | `gita/words/gita-words-itihaasa.tex` | `gitawords` |
| Rāmāyaṇaratnākara | `RamayanaRatnakara/RamayanaRatnakara-itihaasa.tex` | `ratnakara` |
| Mahābhārata, one PDF per parva | `Mahabharatam/Mahabharatam-itihaasa.tex` | `mbh01` … `mbh18` |
| Pūjā-vidhānam, vaidika edition | `puja-vidhanam/pujavidhanam-vaidika-ornate.tex` | `puja` |

## Building

Needs XeLaTeX (TeX Live 2023 was used) with `pgfornament`, the fonts Sanskrit 2003, [Adishila](https://adishila.com/) (Heavy for the titles, Bold for the small headings) and EB Garamond (in `/usr/share/fonts/truetype/ebgaramond/`), `pdftotext`, and Python 3 with `pypdf`. Clone this repository and the book's repository side by side, then run from here:

```
git clone https://github.com/stotrasamhita/stotra-utils.git
git clone https://github.com/stotrasamhita/gita.git
cd stotra-utils
bash build.sh gita mbh04      # only these
bash build.sh                 # every proofread book
```

While it runs, it prints what each job is doing: the pass, the pages set so far (every 15 seconds; `EVERY=5` for more often), making the PDF, checking.

A book whose files have not changed since its last build is skipped; `FORCE=1 bash build.sh gita` builds it anyway.

Of the Mahābhārata, only Virāṭaparva (`mbh04`) has been proofread, so only that PDF is published; the other parvas are built only when named.

The separate pūjās are built by `puja-vidhanam/pujas-kindle-scribe-pdf/tex2pdf.sh`, whose template loads the same file.

Each build is checked (`check.py`): the last verse number of every section against the source, TeX errors, missing letters, lines too wide, stranded headings, links and bookmarks. Work files go to `~/.cache/itihaasa`.

In a master file:

- The three closing flowers are links: the big one opens the index page that lists the chapter, the small ones the start of the chapter. In Puja-vidhanam, `\hyperref[label]{\closesection}` in a source sends the small flowers to that label instead.
- `\VerseTotalstrue` prints, above each closing line, the number of verses in the section, in the kāṇḍa or parva so far, and in the book so far (`\SectionLoc` is its first word, `सर्गे` or `अध्याये`).
- `\input{../stotra-utils/ramayana-dhyana}` puts a dhyāna-śloka on each kāṇḍa's title page (the three Vālmīki editions); `\kandadhyana{number}{line}{line}` sets one.
- `\RunOnfalse` starts every section on a new page (Gītā, Ratnākara); otherwise sections follow on.
- `\ListSectionstrue` gives a contents list by name; otherwise each part gets a grid of numbers.
- `\def\ItihaasaShloka{hypershloka}` before the style is loaded names the book's own verse macros, if they are not in `shloka.sty` (Gītā words).
- `\inputbook{file}` reads a source file and recognises its closing line (`॥इति …॥`), so the sources need no changes.

## Corrections from the review site

`apply_corrections.py` takes the editor's corrections from [lipi-dṛṣṭi](https://stotrasamhita.github.io/lipi-drishti/stotrasamhita/) and puts them into the text. In a clone of any text that has a page there:

```
python3 ../stotra-utils/apply_corrections.py            # shows what it would change
python3 ../stotra-utils/apply_corrections.py --write    # changes the files
```

Every such repository also runs it once a day, and pushes: its `.github/workflows/apply-corrections.yml` calls the one here. "Run workflow" on its Actions page does it at once. What it leaves alone, and why, is listed in the summary of the run. How questions get onto the site: [`review/stotrasamhita/README.md`](https://github.com/stotrasamhita/lipi-drishti/blob/main/review/stotrasamhita/README.md) in lipi-drishti.

The order, each night: corrections into the texts, the review pages built again from the texts, then the verses below into the stotra books.

## Verses taken from the full texts

`sync_verses.py` keeps the verses of the stotra repositories the same as in the full texts. A correction is made in the full text; once a day each stotra repository copies the verses that have changed and pushes them to its default branch (its `.github/workflows/sync-verses.yml` calls the one here). It never writes a verse whose number looks wrong, or a word that carries a footnote: it reports them, and the run fails so that GitHub sends a mail. The head of the script describes the three small files each repository needs. PDFs are not built again.

| Full text | Stotra repositories |
|---|---|
| `ValmikiRamayanam-GitaPress` | `valmiki-ramayana-stotra-sudha`, `stotra-sangrahah`, `RamayanaRatnakara` |
| `AdhyatmaRamayanam` | `adhyatma-ramayana-stotra-sudha`, `stotra-sangrahah`, `RamayanaRatnakara` |
