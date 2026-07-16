# Known limitations

## Multi-column PDF layout can interleave text from adjacent articles/ads

`extract.py` uses pdfplumber's default text extraction, which reads
roughly left-to-right, top-to-bottom across the full page. On pages
laid out in multiple newspaper columns, this can interleave lines
from unrelated, side-by-side columns instead of reading one column
straight through.

This matters most when a word is hyphenated across a line break
(common in old justified newspaper typesetting). Example, from
`data/processed/da_lavoz_1968_02_02.txt` (a legal-services ad about
real estate transactions, sitting next to an unrelated beauty salon
ad):

```
nning, Beauty Salon B Kalua ■ game
probate, and real estate trans[SHY] Closed Mondays n ■
actions, and David W. Mitchell more
Open Late B — Open
```

The word "transactions" was split as "trans-" / "actions" in the
original layout. Because the columns got interleaved, the second
half ("actions") doesn't even end up adjacent to "trans" in the
extracted text — a whole unrelated ad ("Closed Mondays", "Open
Late") is stitched in between. `[SHY]` marks a Unicode soft-hyphen
character (U+00AD) that the PDF's text layer preserves at these
line-break points.

**Effect on `tag.py`:** without handling this, `\btrans\b` would
match the first half of hyphenated words like "trans-actions",
"trans-portation", "trans-fer" as if "trans" were a standalone word
— a major source of false positives for keywords like "Trans" and
"Homo".

**Current mitigation:** `tag.py` skips any keyword match that is
immediately followed by a soft-hyphen character
(`is_hyphenation_artifact()`), since that's a reliable signal the
"word" is actually a fragment continuing elsewhere. This prevents
the miscount (confirmed: cut matches from 184 → 152 total).

**What it doesn't fix:** the filter only prevents false positives —
it does not reconstruct the original word or word order. If a
keyword itself happens to span a hyphenation break (e.g.
"Transgender" split as "Trans-" / "gender"), it won't be detected as
a match at all, since the two halves are never rejoined. Given the
column-interleaving problem, rejoining them reliably would require a
layout-aware re-extraction (e.g. detecting column boundaries and
reading each column top-to-bottom before moving to the next), which
is out of scope for now.

**If this needs revisiting later:** look at pdfplumber's
`extract_text(layout=True)` mode, or column-detection via
`page.extract_words()` + clustering by x-position, in `extract.py`.

# Archive coverage gaps

## 1980–2010 remains uncovered

`data/raw_pdfs/` has no issues at all from 1980 through 2010. Per
`data/references/LGBTQ+ Activism Timeline (Cohesive).pdf`, this
window covers a substantial chunk of this campus's LGBTQ+ history:
the AIDS crisis era, GAYLEAF (the LGBTQ faculty/staff association,
active roughly late 1980s–2000), and the 1989 story of two English
faculty publicly coming out to students. None of that can be
surfaced by `tag.py` no matter how the keyword list is tuned, since
the source issues themselves aren't in the collection.

## 2011–2016 is now filled and shows real coverage

21 PDFs spanning 2011–2016 were added to `data/raw_pdfs/` after the
initial archive build and have since been run through `extract.py`
and `tag.py` (bringing the total to 174 PDFs / 1,740 matches). This
window is not just noise — it shows substantive coverage, including:
a Transgender Day of Remembrance event, a recurring "Queer and Trans
Week," HIV/AIDS-era health coverage, the 2013 marriage equality
debate, and early mentions of what later became the "Queer & Now"
conference. It doesn't reach back far enough to cover GAYLEAF or the
AIDS-crisis founding era described above, but it meaningfully
narrows the 1980–2016 gap.

# Data awaiting review

## Interview transcripts in data/references/ — not yet processed

A small number of oral history interview transcripts have been added
to `data/references/`, alongside the existing institutional
reference documents (activism timeline, Pride Center guidebook).
Topic area is roughly LGBTQ+ organizing / Pride Center history at
Foothill-De Anza, consistent with the other material in that folder.

These were collected by someone other than the current project owner,
prior to this project, and their consent/provenance status is
unknown. **They have not been opened, read, tagged, or run through
`tag.py` or any other part of the pipeline, and their content is not
referenced anywhere in this repo.** They should stay untouched until
a provenance/consent review has been done and a decision is made
about how (or whether) they can be used.

The original filenames included real names, so the files have been
renamed to neutral, sequential identifiers (`transcript_01.pdf`,
`transcript_02.pdf`, etc.) via `src/anonymize_transcripts.py`. The
real-name-to-neutral-name mapping lives in
`data/references/_private_mapping.csv`, which is excluded from git
(see `.gitignore`) and is the only place that mapping should exist.
