"""Rewrite the dissertation from the hybrid model to a modified EfficientNetB3.

The edits live in `revisions.json`, not in this file, so the wording can be
reviewed without reading Python. That file holds three things:

* `phrases`    - substring substitutions applied to every paragraph. Used where
                 a sentence stays valid once the architecture is renamed.
* `paragraphs` - full replacements keyed by a distinctive prefix of the
                 ORIGINAL text. Used where the argument itself has to change.
* `tables`     - measured values to write into a table, keyed by table index.
* `figures`    - media parts to swap for regenerated diagrams.

Formatting is preserved by rewriting the text of a paragraph's first run and
clearing the others, so paragraph styles, headings and numbering survive.

    python rewrite_docx.py ORIGINAL.docx OUTPUT.docx figures/

Every paragraph key must match something in the source document. A key written
against already-substituted text would silently do nothing, so unmatched keys
are reported and exit the process non-zero.
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

import docx

REVISIONS = json.loads((Path(__file__).parent / "revisions.json").read_text(encoding="utf-8"))
PHRASES: list[tuple[str, str]] = [(old, new) for old, new in REVISIONS["phrases"]]
PARAGRAPHS: dict[str, str] = REVISIONS["paragraphs"]
FIGURE_SWAPS: dict[str, str] = REVISIONS["figures"]
TABLES: dict[str, list[list[str]]] = REVISIONS.get("tables", {})


def set_paragraph_text(paragraph, text: str) -> None:
    """Replace a paragraph's text, keeping its style and first run's formatting."""
    if not paragraph.runs:
        paragraph.add_run(text)
        return
    paragraph.runs[0].text = text
    for run in paragraph.runs[1:]:
        run.text = ""


def rewrite_text(document) -> tuple[int, int, set[str]]:
    paragraph_hits = 0
    phrase_hits = 0
    matched: set[str] = set()

    table_paragraphs = [
        para
        for table in document.tables
        for row in table.rows
        for cell in row.cells
        for para in cell.paragraphs
    ]

    for paragraph in list(document.paragraphs) + table_paragraphs:
        original = paragraph.text
        if not original.strip():
            continue

        # A full-paragraph replacement wins over phrase substitution.
        replaced = False
        for prefix, new_text in PARAGRAPHS.items():
            if original.strip().startswith(prefix):
                set_paragraph_text(paragraph, new_text)
                matched.add(prefix)
                paragraph_hits += 1
                replaced = True
                break
        if replaced:
            continue

        updated = original
        for old, new in PHRASES:
            if old in updated:
                updated = updated.replace(old, new)
        if updated != original:
            set_paragraph_text(paragraph, updated)
            phrase_hits += 1

    return paragraph_hits, phrase_hits, matched


def rewrite_tables(document) -> int:
    """Overwrite table cells with measured values, keeping the table's styling.

    The replacement must match the table's shape exactly. A table that has
    grown or shrunk since the revision was written would otherwise be filled in
    against the wrong columns, so a mismatch raises instead of guessing.
    """
    rewritten = 0
    for index_text, rows in TABLES.items():
        table = document.tables[int(index_text)]

        # Measured results need rows the projected table did not have. Grow the
        # table by cloning its last row, which carries the borders, shading and
        # cell widths, so added rows are indistinguishable from the original.
        while len(table.rows) < len(rows):
            template = copy.deepcopy(table.rows[-1]._tr)
            table.rows[-1]._tr.addnext(template)

        if len(rows) != len(table.rows):
            raise ValueError(
                f"Table {index_text} has {len(table.rows)} rows, replacement has {len(rows)}"
            )
        for table_row, new_row in zip(table.rows, rows):
            if len(new_row) != len(table_row.cells):
                raise ValueError(
                    f"Table {index_text} row width {len(table_row.cells)} != {len(new_row)}"
                )
            for cell, text in zip(table_row.cells, new_row):
                paragraph = cell.paragraphs[0]
                set_paragraph_text(paragraph, text)
                for extra in cell.paragraphs[1:]:
                    set_paragraph_text(extra, "")
        rewritten += 1
    return rewritten


def swap_figures(document, figures_dir: Path) -> int:
    swapped = 0
    for part in document.part.package.iter_parts():
        name = part.partname.split("/")[-1]
        if name in FIGURE_SWAPS:
            replacement = figures_dir / FIGURE_SWAPS[name]
            if replacement.exists():
                part._blob = replacement.read_bytes()
                swapped += 1
    return swapped


def main() -> int:
    source, destination, figures = (Path(arg) for arg in sys.argv[1:4])
    shutil.copy(source, destination)
    document = docx.Document(str(destination))

    # Deliberately a single pass. Re-running phrase substitution over the
    # replacement paragraphs would corrupt them: they legitimately mention
    # "224 x 224" when contrasting B3 against the smaller backbones, and a
    # second pass rewrites that comparison into nonsense.
    paragraph_hits, phrase_hits, matched = rewrite_text(document)
    tables = rewrite_tables(document)
    swapped = swap_figures(document, figures)
    document.save(str(destination))

    print(f"paragraphs rewritten : {paragraph_hits}")
    print(f"phrase substitutions : {phrase_hits}")
    print(f"tables rewritten     : {tables}/{len(TABLES)}")
    print(f"figures replaced     : {swapped}/{len(FIGURE_SWAPS)}")
    print(f"saved                : {destination}")

    unmatched = [key for key in PARAGRAPHS if key not in matched]
    if unmatched:
        print(f"\nERROR: {len(unmatched)} replacement(s) never fired:")
        for key in unmatched:
            print(f"  - {key[:100]}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
