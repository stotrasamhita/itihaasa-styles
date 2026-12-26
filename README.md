# itihaasa-styles

The ornate Kindle Scribe design shared by the itihāsa books. Keep this folder beside the book repositories: each master loads it with

```tex
\documentclass[oneside,12pt]{book}
\usepackage{../itihaasa-styles/itihaasa}
```

`itihaasa.sty` draws the title pages, headings, colophons, indexes, heads and feet. Verses are always set by the book's own `shloka.sty`, unmodified.

| Book | Master file | Build job |
|---|---|---|
| Adhyātma Rāmāyaṇa | `AdhyatmaRamayanam/AdhyatmaRamayanam-itihaasa.tex` | `adhyatma` |
| Vālmīki Rāmāyaṇa | `ValmikiRamayanam/ValmikiRamayanam-itihaasa.tex` | `valmiki` |
| Vālmīki, Gita Press | `ValmikiRamayanam-GitaPress/ValmikiRamayanam-GitaPress-itihaasa.tex` | `gitapress` |
| Vālmīki, Baroda edition (Tokunaga) | `ValmikiRamayanam-MuneoTokunaga/ValmikiRamayanam-MuneoTokunaga-itihaasa.tex` | `tokunaga` |
| Bhagavadgītā | `gita/gita-itihaasa.tex` | `gita` |
| Rāmāyaṇaratnākara | `RamayanaRatnakara/RamayanaRatnakara-itihaasa.tex` | `ratnakara` |
| Mahābhārata, one PDF per parva | `Mahabharatam/Mahabharatam-itihaasa.tex` | `mbh01` … `mbh18` |

## Building

Needs XeLaTeX (TeX Live 2023 was used) with `pgfornament`, the fonts Sanskrit 2003 and EB Garamond (in `/usr/share/fonts/truetype/ebgaramond/`), `pdftotext`, and Python 3 with `pypdf`. Clone this repository and the book's repository side by side, then run from here:

```
git clone https://github.com/stotrasamhita/itihaasa-styles.git
git clone https://github.com/stotrasamhita/gita.git
cd itihaasa-styles
bash build.sh gita mbh04      # only these
bash build.sh                 # everything
```

Of the Mahābhārata, only Virāṭaparva (`mbh04`) has been proofread, so only that PDF is published.

Each build is checked (`check.py`): the last verse number of every section against the source, TeX errors, missing letters, lines too wide, stranded headings, links and bookmarks. Work files go to `~/.cache/itihaasa`.

In a master file:

- `\RunOnfalse` starts every section on a new page (Gītā, Ratnākara); otherwise sections follow on.
- `\ListSectionstrue` gives a contents list by name; otherwise each part gets a grid of numbers.
- `\inputbook{file}` reads a source file and recognises its closing line (`॥इति …॥`), so the sources need no changes.
