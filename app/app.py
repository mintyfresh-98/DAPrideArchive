"""
app.py

A small Streamlit web app for browsing the keyword matches that
tag.py found in the La Voz archive. Lets you filter by keyword and
year, and see each match's snippet and source PDF.

Streamlit is a Python library for building simple, interactive web
apps without writing any HTML/JavaScript - you write a normal-looking
Python script, and Streamlit turns each line that calls one of its
functions (st.title(), st.dataframe(), etc.) into a piece of the
page. It's not run like a normal script (`python3 app.py`) - instead
you run it with the `streamlit` command, from the project root:

    streamlit run app/app.py

That starts a local web server and opens the app in your browser.

One Streamlit concept worth knowing up front: this whole script
re-runs top to bottom every time you interact with a widget (move a
slider, change a dropdown). That's normal and is how Streamlit apps
work - it's why we cache the slow part (loading the CSV) below.
"""

import os
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# By default this app reads the small, hand-curated sample_matches.csv
# (safe to deploy publicly - see NOTES.md for why the full dataset
# isn't). To browse the full data/output/keyword_matches.csv locally
# instead, set the LAVOZ_MATCHES_CSV environment variable to its path
# before running streamlit, e.g.:
#
#   LAVOZ_MATCHES_CSV=data/output/keyword_matches.csv streamlit run app/app.py
#
# We use an environment variable rather than a hardcoded flag in this
# file on purpose: a flag you edit and forget to switch back is easy
# to accidentally commit and deploy. An env var isn't part of the
# file's content at all, so the deployed app always falls back to the
# safe default with nothing to accidentally expose - you have to
# deliberately set it in your own shell to see the full dataset.
DEFAULT_MATCHES_CSV = PROJECT_ROOT / "data" / "sample_matches.csv"

_env_path = os.environ.get("LAVOZ_MATCHES_CSV")
MATCHES_CSV = Path(_env_path) if _env_path else DEFAULT_MATCHES_CSV
USING_FULL_DATASET = bool(_env_path)


# @st.cache_data tells Streamlit "run this function once, remember
# the result, and reuse it" instead of re-reading the CSV from disk
# on every single interaction (every slider move, every dropdown
# change). Without this, the app would re-load the file constantly
# and feel sluggish.
@st.cache_data
def load_matches() -> pd.DataFrame:
    df = pd.read_csv(MATCHES_CSV)

    # The "file" column looks like "da_lavoz_1967_09_11.txt". Splitting
    # on "_" gives ["da", "lavoz", "1967", "09", "11.txt"], so the
    # year is always the 3rd piece (index 2). We add it as a new
    # "year" column so we can filter/sort by it.
    df["year"] = df["file"].str.split("_").str[2].astype(int)

    return df


def main():
    # st.set_page_config() customizes the browser tab; must be the
    # first Streamlit command in the script.
    st.set_page_config(page_title="Queer Lineages", layout="wide")

    # Hero section: st.markdown() with unsafe_allow_html=True lets us
    # drop in raw HTML/CSS for layout Streamlit's built-in widgets
    # don't support directly (custom fonts, precise spacing, etc.).
    # This block is static markup - no scripts, no external requests -
    # so allowing HTML here doesn't open up anything unsafe.
    st.markdown("""
<div style="padding: 1rem 0 1.5rem;">
  <p style="font-size: 13px; color: #999; letter-spacing: 0.04em; text-transform: uppercase; margin: 0 0 6px;">De Anza Pride Center</p>
  <h1 style="font-size: 36px; font-weight: 600; margin: 0 0 8px; font-family: Georgia, serif;">Queer Lineages</h1>
  <p style="font-size: 16px; color: #666; margin: 0; max-width: 480px;">A searchable archive of LGBTQ+ history in De Anza's student newspaper, 1967–2018.</p>
</div>
""", unsafe_allow_html=True)

    st.markdown("""
<svg width="100%" viewBox="0 0 680 200" role="img" style="margin: 8px 0 24px; border-radius: 12px;">
  <title>Timeline thread illustration</title>
  <desc>A warm-toned illustration of a thread connecting archival newspaper fragments across decades, from 1975 to 2026.</desc>
  <rect x="0" y="0" width="680" height="200" fill="#FAECE7" rx="12"/>
  <rect x="40" y="40" width="90" height="120" fill="#F5C4B3" rx="4" transform="rotate(-4 85 100)"/>
  <rect x="295" y="50" width="90" height="120" fill="#F0997B" rx="4" transform="rotate(3 340 110)"/>
  <rect x="550" y="42" width="90" height="120" fill="#D85A30" rx="4" transform="rotate(-2 595 102)"/>
  <path d="M85 100 C 200 60, 250 150, 340 110 S 480 60, 595 102" fill="none" stroke="#993C1D" stroke-width="1.5" stroke-dasharray="4 4"/>
  <circle cx="85" cy="100" r="4" fill="#4A1B0C"/>
  <circle cx="340" cy="110" r="4" fill="#4A1B0C"/>
  <circle cx="595" cy="102" r="4" fill="#4A1B0C"/>
  <text x="85" y="180" text-anchor="middle" font-size="12" fill="#4A1B0C" font-family="sans-serif">1975</text>
  <text x="340" y="180" text-anchor="middle" font-size="12" fill="#4A1B0C" font-family="sans-serif">2016</text>
  <text x="595" y="180" text-anchor="middle" font-size="12" fill="#4A1B0C" font-family="sans-serif">2026</text>
</svg>
""", unsafe_allow_html=True)

    with st.expander("About this project", expanded=False):
        st.markdown("""
For decades, *La Voz* — De Anza's student newspaper — has quietly documented the college's queer history: organizing, joy, backlash, and belonging. Much of it was never indexed or searchable.

This project extracts and tags that coverage across 174 digitized issues, spanning 1967 to 2018. It also documents what's missing: a real gap from 1980 to 2010, including the founding of GAYLEAF and the AIDS crisis era, that the newspaper record alone can't recover.

Prior oral history material referenced during this project is intentionally excluded pending a consent and provenance review — this archive treats who gets named, and on what terms, as a real editorial decision, not an afterthought.
        """)

    # Make it obvious which dataset is loaded, since the two have very
    # different sizes/scope (curated public sample vs. full archive).
    if USING_FULL_DATASET:
        st.caption(f"📂 Full dataset (via LAVOZ_MATCHES_CSV): {MATCHES_CSV.name}")
    else:
        st.caption("📄 Public sample dataset (sample_matches.csv)")

    if not MATCHES_CSV.exists():
        # st.error() shows a red message box instead of crashing, so
        # someone opening the app without having run tag.py yet gets
        # a helpful message instead of a traceback.
        hint = (
            "Run `python3 src/tag.py` first to generate it."
            if USING_FULL_DATASET
            else "Check that data/sample_matches.csv exists in the repo."
        )
        st.error(f"Couldn't find {MATCHES_CSV}. {hint}")
        return

    df = load_matches()

    # st.sidebar puts these controls in a panel on the left instead
    # of the main page, which keeps the results area uncluttered.
    st.sidebar.header("Filters")

    all_keywords = sorted(df["keyword"].unique())
    selected_keywords = st.sidebar.multiselect(
        "Keyword",
        options=all_keywords,
        default=all_keywords,  # start with everything selected
    )

    min_year, max_year = int(df["year"].min()), int(df["year"].max())
    selected_years = st.sidebar.slider(
        "Year range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year),  # a tuple gives a two-handed range slider
    )

    # Build a boolean mask (a True/False value for every row) marking
    # which rows satisfy both filters, then use it to select those
    # rows out of the full DataFrame. This is the standard pandas way
    # to filter a table.
    mask = (
        df["keyword"].isin(selected_keywords)
        & df["year"].between(selected_years[0], selected_years[1])
    )
    filtered = df[mask]

    st.write(f"**{len(filtered)}** matches (out of {len(df)} total)")

    # Reorder/rename columns for display purposes only (doesn't
    # change the underlying data) - source_pdf and snippet are what
    # the user most wants to see, so put them front and center.
    display_df = filtered[["year", "keyword", "page", "source_pdf", "snippet"]].rename(
        columns={
            "year": "Year",
            "keyword": "Keyword",
            "page": "Page",
            "source_pdf": "Source PDF",
            "snippet": "Snippet",
        }
    )

    # st.dataframe() renders an interactive table: sortable columns,
    # a search-ish scrollbar, and it resizes to the browser window.
    # width="stretch" makes it fill the available horizontal space.
    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True,
    )


# Streamlit scripts don't strictly need this `if __name__ == "__main__"`
# guard (streamlit run always executes the whole file top to bottom
# anyway), but it's kept here as a familiar, standard Python pattern.
if __name__ == "__main__":
    main()
