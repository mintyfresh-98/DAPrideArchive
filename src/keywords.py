"""
keywords.py

A starting list of LGBTQ+-related search terms used to scan the
digitized La Voz archive for potentially relevant articles.

This is intentionally just a list of *data* (no logic) so that other
scripts, like tag.py, can import it with:

    from keywords import KEYWORDS

Keeping the word list separate from the scanning logic means you can
add/remove/edit search terms here without touching tag.py at all.

A note on ambiguity: some of these terms have unrelated meanings too
(e.g. "Gay" as a surname, "Homo" in "Homo sapiens", "Trans" inside
"transportation", "Queer" used historically to mean "odd/strange",
"GSA" as in the federal General Services Administration, "civil
rights" and "discrimination" as general (not LGBTQ+-specific) terms,
"march"/"rally"/"protest" covering any campus activism, not just
LGBTQ+ activism). tag.py handles the "Trans"-inside-"transportation"
problem by only matching whole words, but it can't tell "Gay" the
surname from "gay" the identity term, or an LGBTQ+ march from an
anti-war march. That's why this list is meant to surface *candidate*
matches with surrounding context for a human to review, not to make
a final yes/no call automatically.
"""

# A plain Python list of strings. Order doesn't matter for matching,
# but keeping it roughly as given makes it easy to scan by eye.
KEYWORDS = [
    # Identity terms
    "LGBT",
    "LGBTQ",
    "GLB",
    "Homosexual",
    "Homo",
    "Queer",
    "Gay",
    "Lesbian",
    "Bisexual",
    "Pansexual",
    "Asexual",
    "Trans",
    "Transgender",
    "Transexual",
    "Transvestite",
    "GAYLEAF",
    "Gender change",

    # Activism / organizing terms
    "Activism",
    "Activist",
    "Protest",
    "Rally",
    "March",
    "Demonstration",
    "Organize",
    "Organizing",
    "Walkout",
    "Sit-in",
    "Discrimination",
    "Civil rights",
    "Gay-Straight Alliance",
    "GSA",
    "Coming out",
    "Pride Center",
    "Pride Week",
]
