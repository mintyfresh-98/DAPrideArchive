"""
anonymize_transcripts.py

One-time utility: renames interview transcript files in
data/references/ (identified by "transcript" appearing somewhere in
the filename) to neutral, sequential names like transcript_01.pdf,
transcript_02.pdf - so real names don't sit in a filename that
anyone browsing the folder, or a future `git log`, could see.

The real-name <-> neutral-name mapping is saved to
data/references/_private_mapping.csv. That CSV is the one sanctioned
place this mapping is allowed to exist - it's listed in .gitignore
so it never gets committed.

Deliberately does NOT print original filenames anywhere. Console
output only ever shows the neutral names, so a real name never ends
up sitting in a terminal scrollback or a saved log file.

Safe to re-run: files already in the transcript_NN.pdf form are
left alone, and any transcripts added later just continue the
existing numbering rather than colliding with it.

Run it from the project root like this:
    python3 src/anonymize_transcripts.py
"""

import csv
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REFERENCES_DIR = PROJECT_ROOT / "data" / "references"
MAPPING_CSV = REFERENCES_DIR / "_private_mapping.csv"

# Matches the neutral naming pattern itself (transcript_01.pdf, etc.),
# so we can tell already-anonymized files apart from ones still
# waiting to be renamed.
NEUTRAL_NAME_PATTERN = re.compile(r"^transcript_(\d+)\.pdf$", re.IGNORECASE)


def load_existing_mapping() -> dict:
    """Load mapping rows saved by a previous run (if any), keyed by
    neutral filename, so we don't lose them or renumber files that
    were already anonymized."""
    if not MAPPING_CSV.exists():
        return {}
    with open(MAPPING_CSV, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return {row["neutral_filename"]: row["original_filename"] for row in reader}


def next_available_number(neutral_filenames) -> int:
    """Find the highest transcript_N.pdf number already in use, so any
    newly-found files continue the sequence instead of colliding."""
    numbers = [
        int(match.group(1))
        for name in neutral_filenames
        if (match := NEUTRAL_NAME_PATTERN.match(name))
    ]
    return max(numbers, default=0) + 1


def main():
    if not REFERENCES_DIR.exists():
        print(f"{REFERENCES_DIR} does not exist - nothing to do.")
        return

    existing_mapping = load_existing_mapping()  # neutral_filename -> original_filename

    # Candidates: PDFs with "transcript" in the filename that are NOT
    # already in the neutral naming scheme. Checking the filename
    # pattern directly (rather than only trusting the mapping file)
    # means this stays correct even if the mapping CSV were deleted
    # or hand-edited.
    candidates = [
        p for p in sorted(REFERENCES_DIR.glob("*.pdf"))
        if "transcript" in p.name.lower() and not NEUTRAL_NAME_PATTERN.match(p.name)
    ]

    if not candidates:
        print("No un-anonymized transcript files found. Nothing to rename.")
        return

    print(f"Found {len(candidates)} transcript file(s) to anonymize.\n")

    next_number = next_available_number(existing_mapping.keys())
    new_rows = []

    for pdf_path in candidates:
        original_name = pdf_path.name
        neutral_name = f"transcript_{next_number:02d}.pdf"
        neutral_path = REFERENCES_DIR / neutral_name

        pdf_path.rename(neutral_path)
        new_rows.append({"original_filename": original_name, "neutral_filename": neutral_name})

        # Only the neutral name is ever printed - the real filename
        # this came from is written straight to the mapping CSV below
        # and nowhere else.
        print(f"  -> {neutral_name}")

        next_number += 1

    # Merge previously-saved rows with the new ones and rewrite the
    # CSV as a single clean file (rather than appending), so there's
    # only ever one header line.
    all_rows = [
        {"original_filename": original, "neutral_filename": neutral}
        for neutral, original in existing_mapping.items()
    ] + new_rows

    with open(MAPPING_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["original_filename", "neutral_filename"])
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"\nRenamed {len(new_rows)} file(s).")
    print(f"Mapping saved to {MAPPING_CSV.relative_to(PROJECT_ROOT)} (git-ignored - see .gitignore).")


if __name__ == "__main__":
    main()
