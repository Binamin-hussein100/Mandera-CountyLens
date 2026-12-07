# build_corpus.py: copy every usable text PDF from RAW_DIR into CORPUS_DIR (corpus/).
# Reads inventory.csv (including hand corrections). Never changes or deletes the originals.
# Skips scanned, broken and duplicate PDFs, and files not about Mandera.
# Usage: uv run python build_corpus.py [--dry-run]
import csv
import os
import shutil
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

RAW_DIR = Path(os.getenv("RAW_DIR") or "raw").expanduser()
CORPUS_DIR = Path(os.getenv("CORPUS_DIR") or "corpus")
INVENTORY = "inventory.csv"
NOT_MANDERA = {"JS_DOM_Group_Project.pdf"}  # text PDFs that are off-topic

# Same document under a different name (different bytes, so inventory.py can't see it).
# Found by comparing text (91-100% identical); see notes.md. {copy to skip: copy kept}
NEAR_DUPLICATES = {
    "MANDERA PBB 20222023 (1) (id 462).pdf": "Mandera County Programme Based Budget 2022-2023.pdf",
    "CBROP 2025.pdf": "Mandera County Budget Review and Outlook Paper 2025.pdf",
    "Mandera County Fiscal Strategy Paper 2019 (KIPPRA repository).pdf": "Mandera County Fiscal Strategy Paper 2019.pdf",
    "County Annual Development Plan FY 2025-2026.pdf": "Mandera County Annual Development Plan 2025-2026.pdf",
    "Annual Development Plan 2024-25.pdf": "Mandera County Annual Development Plan 2024-2025.pdf",
    "2014-12-09 Mandera County- Drought Early Warning Bulletin for November 2014.pdf": "2014-11 Mandera drought early warning bulletin.pdf",
    "2015-05-20 Mandera County- Drought Early Warning Bulletin for April 2015.pdf": "2015-04 Mandera drought early warning bulletin.pdf",
    "2021-11-11 Mandera County- Drought Early Warning Bulletin for October 2021.pdf": "2021-10 Mandera drought early warning bulletin.pdf",
    "2025-11-13 Multi-Sector Needs Assessment (MSNA)- Host Communities and Affected Populations in Garissa, Mandera, Marsabit & Turkana Counties - June 202.pdf": "REACH MSNA host communities factsheet June 2025.pdf",
    "The effects of contractual requirements on financial perforance of mandera county government head office project.pdf": "The effects of contractual requirements on financial performance of Mandera county goverment head office project.pdf",
}


def skip_reason(row):
    """Why a PDF is left out, or "" if it goes into the corpus."""
    if row["broken"] == "True":
        return "broken"
    if row["scanned"] == "True":
        return "scanned"
    if row["duplicate_of"] or row["same_name_as"] or Path(row["file"]).name in NEAR_DUPLICATES:
        return "duplicate"
    if Path(row["file"]).name in NOT_MANDERA:
        return "not about Mandera"
    return ""


def main():
    dry_run = "--dry-run" in sys.argv
    rows = list(csv.DictReader(open(INVENTORY, encoding="utf-8")))
    keep = [r for r in rows if not skip_reason(r)]
    skipped = Counter(skip_reason(r) for r in rows if skip_reason(r))

    print(f"{len(rows)} PDFs in {INVENTORY}: keeping {len(keep)}, skipping {sum(skipped.values())} {dict(skipped)}")
    if dry_run:
        print("Dry run: nothing copied.")
        return

    CORPUS_DIR.mkdir(exist_ok=True)
    copied = 0
    for r in keep:
        src, dst = RAW_DIR / r["file"], CORPUS_DIR / Path(r["file"]).name
        if dst.exists() and dst.stat().st_size == src.stat().st_size:
            continue  # already copied
        shutil.copy2(src, dst)
        copied += 1

    # Remove copies in corpus/ that are no longer selected (the originals in RAW_DIR stay).
    names = {Path(r["file"]).name for r in keep}
    extra = sorted(p for p in CORPUS_DIR.glob("*.pdf") if p.name not in names)
    for p in extra:
        p.unlink()
    total = len(list(CORPUS_DIR.glob("*.pdf")))
    print(f"Copied {copied} new PDFs, removed {len(extra)} no longer selected. {CORPUS_DIR}/ now holds {total} PDFs.")
    for p in extra:
        print(f"  removed: {p.name}")


if __name__ == "__main__":
    main()
