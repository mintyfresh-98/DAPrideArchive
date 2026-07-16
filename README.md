![Queer Lineages](assets/hero.svg)

# Queer Lineages
_A searchable archive of LGBTQ+ history in De Anza's student newspaper, 1967–2018._

### La Voz Archive

Tools for digitizing and searching De Anza College's student newspaper,
*La Voz*, for LGBTQ+ identity and activism/organizing coverage.

The project has three stages, each a separate Python script, plus a
small web app to browse the results:

1. **`extract.py`** — pulls text out of scanned/PDF newspaper issues.
2. **`tag.py`** — scans that text for a list of search terms and logs
   every match with surrounding context.
3. **`app/app.py`** — a Streamlit app for filtering and browsing those
   matches in a browser.

See [`NOTES.md`](NOTES.md) for known limitations, archive coverage
gaps, and data that's intentionally not yet processed (pending a
consent review).

## Project layout

```
data/
  raw_pdfs/            PDF scans of La Voz issues (input - not modified)
  processed/           extracted plain text, one .txt per PDF (from extract.py)
  output/              keyword_matches.csv (from tag.py) - full dataset, not committed
  sample_matches.csv   small, hand-picked public sample - what app.py uses by default
  references/          background reading - institutional history docs and
                       interview transcripts (see NOTES.md before touching these)
src/
  extract.py                PDF -> text
  keywords.py               the search term list
  tag.py                    text -> keyword_matches.csv
  anonymize_transcripts.py  one-time utility, see NOTES.md
app/
  app.py         Streamlit search/browse UI
assets/
  hero.svg           timeline illustration embedded in this README
  sample_pdfs/       the ~14 source PDFs referenced by sample_matches.csv,
                     so the deployed app's "Open source PDF" buttons work
                     without needing the full raw_pdfs/ archive
.streamlit/
  config.toml    custom theme (colors, font) for the app
```

## Setup

You need Python 3.9+ and pip. From the project root:

```
python3 -m pip install -r requirements.txt
```

This installs:
- `pdfplumber` — reads text out of PDF files
- `pandas` — the table/DataFrame library the Streamlit app uses to
  filter results
- `streamlit` — turns `app/app.py` into a browser-based app

## Running the pipeline

Run these in order from the project root. Each one reads the
previous stage's output, so re-run them in sequence any time the
input PDFs change.

### 1. Extract text from the PDFs

```
python3 src/extract.py
```

Reads every `.pdf` in `data/raw_pdfs/`, pulls out its text page by
page, and writes one matching `.txt` file per PDF into
`data/processed/`. Prints `[OK]`/`[FAIL]`/`[WARN]` per file and a
summary at the end. This step always reprocesses every PDF it finds
(it doesn't skip files that already have a `.txt` output), so it's
safe to re-run any time — existing output just gets overwritten with
the same result.

### 2. Tag the text for keyword matches

```
python3 src/tag.py
```

Scans every `.txt` file in `data/processed/` against the search
terms in `src/keywords.py`, and writes every match to
`data/output/keyword_matches.csv` with columns:

| column | meaning |
|---|---|
| `file` | the `.txt` file the match came from |
| `source_pdf` | the original PDF filename in `data/raw_pdfs/` |
| `keyword` | which search term matched |
| `page` | which page of the original PDF (based on page-break markers `extract.py` inserts) |
| `snippet` | ~80 characters of surrounding text, for context |

Prints a per-file match count and a summary of matches by keyword.

### 3. Browse the results in the Streamlit app

```
streamlit run app/app.py
```

Opens a browser tab at `http://localhost:8501` with:
- a **Keyword** filter (multi-select, sidebar)
- a **Year range** filter (slider, sidebar) — year is parsed straight
  out of each filename (`da_lavoz_1975_02_28.txt` → 1975)
- a table of matching rows showing year, keyword, page, source PDF,
  and snippet

By default the app reads `data/sample_matches.csv` (the small,
hand-picked public sample — see below) — this is what's used when the
app is deployed publicly. To browse the full `data/output/keyword_matches.csv`
locally instead, set the `LAVOZ_MATCHES_CSV` environment variable:

```
LAVOZ_MATCHES_CSV=data/output/keyword_matches.csv streamlit run app/app.py
```

A caption at the top of the page always shows which dataset is
currently loaded. If you see an error that a CSV file doesn't exist,
run `src/tag.py` first (for the full dataset) or check that
`data/sample_matches.csv` exists (for the default/public one).

## Adding new PDFs to the archive

1. Drop the new PDF(s) into `data/raw_pdfs/`. Filenames should follow
   the existing `da_lavoz_YYYY_MM_DD.pdf` pattern so the year-based
   filtering in the Streamlit app works correctly.
2. Re-run the pipeline in order:
   ```
   python3 src/extract.py
   python3 src/tag.py
   ```
   Both scripts always process the *entire* `data/raw_pdfs/` folder,
   not just new files, so this regenerates everything from scratch
   — that's expected and safe, just slower than an incremental update
   would be.
3. Refresh (or restart) the Streamlit app to see the new matches.

## The keyword system

`src/keywords.py` is just a plain list of search terms (`KEYWORDS`),
split into two groups: LGBTQ+ identity terms (Gay, Trans, Queer,
LGBTQ, etc.) and activism/organizing terms (Protest, Rally, Civil
rights, Coming out, etc.). It's intentionally just data — edit that
one file to add, remove, or adjust search terms; you don't need to
touch `tag.py` at all.

A few things worth knowing about how matching works:

- **Whole-word matching.** Searching for "Trans" won't match inside
  "transportation" — `tag.py` requires the term to stand alone as a
  word (with basic support for plurals and multi-word phrases like
  "Civil rights").
- **Ambiguous terms are expected.** Several of these words have
  unrelated meanings too — "Gay" as a surname, "March" as a calendar
  month, "GSA" as a federal agency, "trans fat," a "Trans-Sierra"
  hike, and so on. `tag.py` isn't trying to auto-classify matches; the
  `snippet` column exists specifically so a human can look at the
  surrounding context and judge each match themselves.
- **Known noise:** "March" in particular matches the month name far
  more often than the activism sense — expect to filter or eyeball
  those results rather than trust the raw count.

See [`NOTES.md`](NOTES.md) for more detail on extraction quirks
(hyphenated words split across newspaper columns) and what years of
the archive are and aren't covered yet.
