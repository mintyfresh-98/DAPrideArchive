"""
tag.py

Scans every .txt file in data/processed/ (the text extracted by
extract.py) for the search terms in keywords.py, and logs every
match to data/output/keyword_matches.csv so a human can review them.

Each row in the CSV records:
    file        - which .txt file the match came from
    source_pdf  - the original PDF filename in data/raw_pdfs/, so you
                  can open the actual scanned page the match came from
    keyword     - which search term matched
    page        - which page of the original PDF it was on (based on
                  the "PAGE BREAK" markers extract.py inserted)
    snippet     - ~80 characters of surrounding text, so you can judge
                  context without opening the file

Run it from the project root like this:
    python3 src/tag.py
"""

from pathlib import Path

# `re` is Python's built-in module for regular expressions - patterns
# used to search text for things more flexible than a plain substring
# match. We use it here for "whole word" matching (see build_pattern).
import re

# `csv` is a built-in module for reading/writing .csv (comma-separated
# values) files - the same format Excel/Google Sheets can open directly.
import csv

# Our own word list, imported from the neighboring keywords.py file.
from keywords import KEYWORDS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
RAW_PDF_DIR = PROJECT_ROOT / "data" / "raw_pdfs"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
OUTPUT_CSV = OUTPUT_DIR / "keyword_matches.csv"

# This must match the marker string extract.py writes between pages,
# so we can count how many page breaks occur before a match to figure
# out which page it's on.
PAGE_BREAK_MARKER = "----- PAGE BREAK -----"

# How many characters of context to grab on either side of a match,
# for the "snippet" column.
CONTEXT_CHARS = 80

# The old La Voz issues were typeset with justified columns, which
# means words at the end of a line often got hyphenated to fit -
# e.g. "transactions" printed as "trans-" / "actions" across two
# lines. The PDF text layer preserves that hyphen as the Unicode
# "soft hyphen" character (U+00AD), which our extract.py script
# didn't strip out. That's a problem for us: "\btrans\b" treats the
# soft hyphen as a word boundary, so it wrongly matches the "trans"
# in "trans­actions" as if it were the standalone word. We filter
# those out below by skipping any match immediately followed by
# this character.
SOFT_HYPHEN = "\xad"


def build_pattern(keyword: str) -> re.Pattern:
    """
    Turn a keyword like "Trans" into a compiled regex that only matches
    it as a whole word (plus a simple optional trailing "s" for basic
    plurals like "Lesbians" or "Queers").

    Why whole-word matching matters: without it, searching for "Trans"
    would also match the middle of "transportation", "translate",
    "transfer", etc. \\b in regex means "word boundary" - the edge
    between a word character (letter/digit/underscore) and a
    non-word character (space, punctuation, start/end of text).
    Wrapping the keyword in \\b...\\b forces it to stand alone.

    Limitation: this simple "add an s" rule won't catch every word
    form (e.g. "Transgendered", "Homosexuality" won't match "Trans"
    or "Homosexual"). That's a reasonable gap for a *starting* list -
    it can be expanded later if review shows we're missing things.
    """
    # re.escape() makes sure any special regex characters in the
    # keyword are treated as literal text rather than regex syntax
    # (this matters for "Sit-in" and "Gay-Straight Alliance", whose
    # hyphens are harmless but good practice to escape anyway).
    #
    # Some of our keywords are multi-word phrases ("Civil rights",
    # "Coming out", "Pride Center"). In the extracted text, two words
    # that were on the same printed line are separated by a plain
    # space - but if the phrase happened to wrap onto a new line, they
    # end up separated by a newline character instead. \s+ means "one
    # or more whitespace characters of any kind," so it matches a
    # space, a newline, or several in a row.
    #
    # Important gotcha: re.escape() itself escapes plain spaces (it
    # turns "a b" into "a\\ b", since a space can be significant in
    # verbose-mode regexes). That means we can't just re.escape() the
    # whole phrase and then swap spaces for \s+ afterward - by then,
    # the space is already hidden behind a backslash, so a naive
    # find-and-replace never finds it and \s+ never gets inserted
    # (an earlier version of this script had exactly that bug, which
    # silently broke every multi-word keyword: they compiled to a
    # pattern that could never match anything). Instead, we split the
    # phrase into individual words *before* escaping each one, then
    # glue them back together with a literal \s+ that we insert
    # ourselves, so it can't get swallowed by re.escape().
    words = keyword.split(" ")
    escaped = r"\s+".join(re.escape(word) for word in words)
    pattern = r"\b" + escaped + r"s?\b"

    # re.IGNORECASE makes the match case-insensitive, so "gay", "Gay",
    # and "GAY" all match the same pattern. re.compile() turns the
    # pattern text into a reusable matcher object - compiling once
    # up front (rather than per file) is more efficient.
    return re.compile(pattern, re.IGNORECASE)


def is_hyphenation_artifact(text: str, match: re.Match) -> bool:
    """True if this match is just the first half of a word that
    continues on the next line/column, split by a soft hyphen
    (see the SOFT_HYPHEN comment above) - not a real standalone word."""
    return match.end() < len(text) and text[match.end()] == SOFT_HYPHEN


def get_page_number(text: str, match_start: int) -> int:
    """Count how many page breaks occur before this match to figure out
    which page (1-indexed) of the original PDF it fell on."""
    breaks_before = text.count(PAGE_BREAK_MARKER, 0, match_start)
    return breaks_before + 1


def get_snippet(text: str, start: int, end: int) -> str:
    """Grab the matched text plus some surrounding context, and clean
    it up so it fits neatly on one line in the CSV."""
    snippet_start = max(0, start - CONTEXT_CHARS)
    snippet_end = min(len(text), end + CONTEXT_CHARS)

    before = text[snippet_start:start]
    matched = text[start:end]
    after = text[end:snippet_end]

    # Wrap the actual match in >> << so it's easy to spot when
    # skimming the CSV later.
    snippet = f"{before}>>{matched}<<{after}"

    # .split() with no argument splits on any run of whitespace
    # (spaces, tabs, newlines) and drops empty pieces; " ".join(...)
    # then glues it back together with single spaces. Net effect:
    # collapse newlines/extra spaces so the snippet stays on one line.
    return " ".join(snippet.split())


def build_pdf_lookup() -> dict:
    """Build a dict mapping a cleaned filename stem (e.g.
    "da_lavoz_1970_01_08") to the *actual* PDF filename in
    data/raw_pdfs/ (e.g. "da_lavoz_1970_01_08 .pdf").

    This exists because extract.py strips stray whitespace from a
    handful of PDF filenames (some in data/raw_pdfs/ have an
    accidental trailing space before ".pdf") when naming the .txt
    files it writes. So a .txt file's name doesn't always match its
    source PDF's name exactly - to reliably map a match in the CSV
    back to the correct original PDF, we rebuild that mapping here
    the same way extract.py built it, rather than just guessing
    the PDF name from the .txt name.
    """
    lookup = {}
    for pdf_path in RAW_PDF_DIR.glob("*.pdf"):
        clean_stem = pdf_path.stem.strip()
        lookup[clean_stem] = pdf_path.name
    return lookup


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    txt_paths = sorted(PROCESSED_DIR.glob("*.txt"))

    if not txt_paths:
        print(f"No text files found in {PROCESSED_DIR}. Run extract.py first.")
        return

    # Compile every keyword's pattern once, up front, and keep them
    # paired with their original (readable) keyword text.
    patterns = [(keyword, build_pattern(keyword)) for keyword in KEYWORDS]

    pdf_lookup = build_pdf_lookup()

    print(f"Scanning {len(txt_paths)} files for {len(KEYWORDS)} keywords...\n")

    total_matches = 0
    files_with_matches = 0
    # A plain dict we'll use to tally how often each keyword shows up,
    # e.g. {"Gay": 12, "Trans": 5, ...}.
    matches_per_keyword = {}

    # newline="" is recommended by Python's csv module docs to avoid
    # extra blank lines showing up on Windows.
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["file", "source_pdf", "keyword", "page", "snippet"])

        for txt_path in txt_paths:
            text = txt_path.read_text(encoding="utf-8")
            file_match_count = 0
            # .get(..., "UNKNOWN") falls back to "UNKNOWN" instead of
            # crashing, in case a .txt file ever exists without a
            # matching PDF (shouldn't happen, but better a visible
            # placeholder in the CSV than a script crash).
            source_pdf = pdf_lookup.get(txt_path.stem, "UNKNOWN")

            for keyword, pattern in patterns:
                # finditer() returns every non-overlapping match of the
                # pattern in the text, one at a time, as Match objects.
                for match in pattern.finditer(text):
                    if is_hyphenation_artifact(text, match):
                        continue

                    page = get_page_number(text, match.start())
                    snippet = get_snippet(text, match.start(), match.end())

                    writer.writerow([txt_path.name, source_pdf, keyword, page, snippet])

                    file_match_count += 1
                    total_matches += 1
                    matches_per_keyword[keyword] = matches_per_keyword.get(keyword, 0) + 1

            if file_match_count:
                files_with_matches += 1
                print(f"  {txt_path.name}: {file_match_count} match(es)")

    print(f"\nDone. {total_matches} total matches across {files_with_matches}/{len(txt_paths)} files.")
    print(f"Results written to {OUTPUT_CSV.relative_to(PROJECT_ROOT)}\n")

    if matches_per_keyword:
        print("Matches by keyword:")
        # sorted(..., key=..., reverse=True) orders the (keyword, count)
        # pairs by count, highest first, so the most common terms show
        # up at the top of the summary.
        for keyword, count in sorted(matches_per_keyword.items(), key=lambda pair: pair[1], reverse=True):
            print(f"  {keyword}: {count}")


if __name__ == "__main__":
    main()
