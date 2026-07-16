"""
extract.py

Reads every PDF in data/raw_pdfs/, pulls out the text, and saves
one .txt file per PDF into data/processed/.

Run it from the project root like this:
    python3 src/extract.py
"""

# `pathlib` gives us an easy, cross-platform way to work with file paths
# (instead of manually joining strings with slashes).
from pathlib import Path

# `pdfplumber` is a third-party library for reading PDFs and extracting
# their text. It's not part of core Python, so it had to be installed
# separately with `pip install pdfplumber`.
import pdfplumber

# Path(__file__) is the path to this script (src/extract.py).
# .resolve() turns it into a full, absolute path.
# .parent twice walks up: src/extract.py -> src/ -> project root.
# We use this so the script works no matter what folder you run it from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_PDF_DIR = PROJECT_ROOT / "data" / "raw_pdfs"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Open one PDF and return all of its text as a single string."""
    page_texts = []

    # pdfplumber.open() reads the PDF. Using `with` ensures the file
    # is automatically closed when we're done, even if something errors.
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            # extract_text() returns the text on that page, or None if
            # the page has no text (e.g. a blank page or a pure image).
            text = page.extract_text()
            if text:
                page_texts.append(text)

    # Join each page's text together, separated by a page-break marker
    # so we can still tell where one page ended and the next began.
    return "\n\n----- PAGE BREAK -----\n\n".join(page_texts)


def main():
    # Make sure the output folder exists before we try to write into it.
    # parents=True creates any missing parent folders too;
    # exist_ok=True means "don't error if it already exists."
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # sorted(...) so the PDFs are processed in a predictable (alphabetical/
    # chronological, given the filenames) order rather than random OS order.
    pdf_paths = sorted(RAW_PDF_DIR.glob("*.pdf"))

    if not pdf_paths:
        print(f"No PDFs found in {RAW_PDF_DIR}")
        return

    print(f"Found {len(pdf_paths)} PDFs. Extracting text...\n")

    successes = 0
    failures = []

    for pdf_path in pdf_paths:
        # .stem strips the folder and the .pdf extension, and .strip()
        # trims stray leading/trailing spaces some filenames have
        # (e.g. "da_lavoz_1970_01_08 .pdf").
        clean_name = pdf_path.stem.strip()
        output_path = PROCESSED_DIR / f"{clean_name}.txt"

        try:
            text = extract_text_from_pdf(pdf_path)

            if not text.strip():
                print(f"  [WARN] {pdf_path.name}: no text extracted (may be a scanned image)")

            # Write the extracted text out to its .txt file.
            # encoding="utf-8" matters here because these are Spanish-
            # language documents with accented characters (á, é, ñ, etc.).
            output_path.write_text(text, encoding="utf-8")
            successes += 1
            print(f"  [OK]   {pdf_path.name} -> {output_path.relative_to(PROJECT_ROOT)}")

        except Exception as error:
            # Catch any error for a single PDF (corrupt file, permission
            # issue, etc.) so one bad file doesn't stop the whole batch.
            failures.append((pdf_path.name, str(error)))
            print(f"  [FAIL] {pdf_path.name}: {error}")

    print(f"\nDone. {successes}/{len(pdf_paths)} PDFs extracted successfully.")
    if failures:
        print(f"{len(failures)} failed:")
        for name, error in failures:
            print(f"  - {name}: {error}")


# This check means "only run main() if this file is executed directly
# (e.g. `python3 src/extract.py`), not if it gets imported by another
# script." It's a standard Python convention.
if __name__ == "__main__":
    main()
