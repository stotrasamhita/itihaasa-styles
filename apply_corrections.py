#!/usr/bin/env python3
"""Take the editor's corrections from the review site (lipi-dṛṣṭi) and put them into the text.

Run it in a clone of the text's own repository:

    python3 ../itihaasa-styles/apply_corrections.py            shows what it would change
    python3 ../itihaasa-styles/apply_corrections.py --write    changes the files

It works for every text that has a page on https://stotrasamhita.github.io/lipi-drishti/stotrasamhita/ and looks up by itself
which pages belong to this repository. lipi-drishti is used from the folder beside this one, or downloaded for the run; the
reading and writing of the TeX is done there (lipi/texbook.py), so there is one reader of the texts and not two.

Only the editor's own edits are written. Those of other reviewers, edits whose line has changed since, and edits in files made by
a script or copied from another text are listed, and left alone. An edit that is already in the text is passed over, so it can be
run as often as one likes.

Exit status: 0 done, 3 something is left to do by hand.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

LIPI = "https://github.com/stotrasamhita/lipi-drishti"


def repo_name(repo):
    url = subprocess.run(["git", "-C", str(repo), "config", "remote.origin.url"], check=True, capture_output=True, text=True).stdout.strip()
    return url.rstrip("/").removesuffix(".git").rsplit("/", 1)[1].lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=".", help="the clone of the text (this folder)")
    ap.add_argument("--lipi", help="a clone of lipi-drishti (the folder beside itihaasa-styles, if it is there)")
    ap.add_argument("--write", action="store_true", help="change the files; without it, only show")
    a = ap.parse_args()
    beside = Path(__file__).resolve().parent.parent / "lipi-drishti"
    with tempfile.TemporaryDirectory() as tmp:
        lipi = Path(a.lipi) if a.lipi else beside
        if not lipi.exists():
            lipi = Path(tmp) / "lipi-drishti"
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", LIPI, str(lipi)], check=True)
            subprocess.run(["git", "-C", str(lipi), "sparse-checkout", "set", "lipi", "review", "books"], check=True)
            subprocess.run(["git", "-C", str(lipi), "checkout", "-q"], check=True)
        sys.path.insert(0, str(lipi))
        sys.dont_write_bytecode = True
        from lipi import texbook
        from lipi.book import read_json

        name, left, found = repo_name(a.repo), 0, False
        for bid, root in texbook.own_books():
            if read_json(root / "source.json")["repo"].rsplit("/", 1)[1].lower() != name:
                continue
            found = True
            print(f"== {bid}")
            left += len(texbook.apply(root, a.repo, a.write, items=texbook.live(bid), by=texbook.EDITORS)[1])
        if not found:
            print(f"{name} has no page on the review site yet")
    return 3 if left else 0


if __name__ == "__main__":
    sys.exit(main())
