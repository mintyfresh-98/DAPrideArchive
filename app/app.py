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

from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MATCHES_CSV = PROJECT_ROOT / "data" / "output" / "keyword_matches.csv"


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
    st.set_page_config(page_title="La Voz Archive Search", layout="wide")

    st.title("La Voz Archive — Keyword Match Search")
    st.caption(
        "Browse the matches tag.py found for LGBTQ+ identity and "
        "activism/organizing terms across the digitized La Voz archive."
    )

    if not MATCHES_CSV.exists():
        # st.error() shows a red message box instead of crashing, so
        # someone opening the app without having run tag.py yet gets
        # a helpful message instead of a traceback.
        st.error(
            f"Couldn't find {MATCHES_CSV.relative_to(PROJECT_ROOT)}. "
            "Run `python3 src/tag.py` first to generate it."
        )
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
