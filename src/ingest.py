"""Ingestion pipeline: load PDF / Markdown / CSV / SQL files, split them into
overlapping chunks, and attach rich metadata for citations.

Every loader returns a list of ``Section`` objects (a logical unit such as a PDF
page, a Markdown heading block, a batch of CSV rows, or one SQL statement).
Sections are then split by a recursive character splitter so that no chunk is
larger than ``chunk_size`` characters, with ``chunk_overlap`` characters carried
over between neighbouring chunks.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from pypdf import PdfReader

from .config import settings

SUPPORTED_EXTENSIONS = {".pdf", ".md", ".markdown", ".txt", ".csv", ".sql"}
CSV_ROWS_PER_SECTION = 25


@dataclass
class Section:
    text: str
    metadata: dict = field(default_factory=dict)


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict


# --------------------------------------------------------------------------- #
# Recursive character splitter
# --------------------------------------------------------------------------- #
DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", "; ", ", ", " ", ""]


def recursive_split(
    text: str,
    chunk_size: int = settings.chunk_size,
    chunk_overlap: int = settings.chunk_overlap,
    separators: list[str] | None = None,
) -> list[str]:
    """Split ``text`` into chunks of at most ``chunk_size`` characters.

    Tries the coarsest separator first (paragraphs), falling back to finer ones
    (lines, sentences, words, characters) only for pieces that are still too
    large. Adjacent pieces are then merged greedily, carrying an overlap tail.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    separators = separators if separators is not None else DEFAULT_SEPARATORS
    sep = next((s for s in separators if s == "" or s in text), "")
    finer = separators[separators.index(sep) + 1:] if sep else []

    pieces = list(text) if sep == "" else [p for p in text.split(sep) if p.strip()]

    # Recursively break down any piece that is still too large.
    atoms: list[str] = []
    for piece in pieces:
        if len(piece) > chunk_size and finer:
            atoms.extend(recursive_split(piece, chunk_size, chunk_overlap, finer))
        else:
            atoms.append(piece)

    return _merge(atoms, sep, chunk_size, chunk_overlap)


def _merge(atoms: list[str], sep: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    length = 0
    for atom in atoms:
        add = len(atom) + (len(sep) if current else 0)
        if current and length + add > chunk_size:
            chunks.append(sep.join(current).strip())
            # Keep a tail of the previous chunk as overlap.
            while current and (length > chunk_overlap or length + add > chunk_size):
                removed = current.pop(0)
                length -= len(removed) + (len(sep) if current else 0)
            add = len(atom) + (len(sep) if current else 0)
        current.append(atom)
        length += add
    if current:
        chunks.append(sep.join(current).strip())
    return [c for c in chunks if c]


# --------------------------------------------------------------------------- #
# Loaders
# --------------------------------------------------------------------------- #
def load_pdf(data: bytes, filename: str) -> list[Section]:
    reader = PdfReader(io.BytesIO(data))
    sections = []
    for i, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            sections.append(Section(text, {"filename": filename, "file_type": "pdf",
                                           "page": i, "section": f"Page {i}"}))
    return sections


_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def load_markdown(data: bytes, filename: str) -> list[Section]:
    """One section per heading block; section name is the heading path."""
    text = data.decode("utf-8", errors="replace")
    sections: list[Section] = []
    path: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body:
            name = " > ".join(path) if path else "Introduction"
            # Prefix the heading path so the chunk is self-describing.
            sections.append(Section(f"[{name}]\n{body}",
                                    {"filename": filename, "file_type": "markdown", "section": name}))

    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            flush()
            buf = []
            level = len(m.group(1))
            path = path[: level - 1] + [m.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return sections


def load_csv(data: bytes, filename: str) -> list[Section]:
    """A schema section, then batches of rows rendered as ``column: value`` pairs.

    Rendering every value next to its column name means BM25 can match exact
    column names and IDs, and the LLM always knows what each value means.
    """
    text = data.decode("utf-8-sig", errors="replace")
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        return []
    header, body = rows[0], rows[1:]
    sections = [Section(
        f"CSV file {filename} has {len(body)} rows and columns: {', '.join(header)}",
        {"filename": filename, "file_type": "csv", "section": "Schema"},
    )]
    for start in range(0, len(body), CSV_ROWS_PER_SECTION):
        batch = body[start:start + CSV_ROWS_PER_SECTION]
        lines = [" | ".join(f"{h}: {v}" for h, v in zip(header, row)) for row in batch]
        end = start + len(batch)
        sections.append(Section("\n".join(lines), {
            "filename": filename, "file_type": "csv", "section": f"Rows {start + 1}-{end}"}))
    return sections


_SQL_NAME = re.compile(
    r"\b(?:CREATE|ALTER)\s+(?:OR\s+REPLACE\s+)?(?:TABLE|VIEW|INDEX|FUNCTION|PROCEDURE)\s+"
    r"(?:IF\s+NOT\s+EXISTS\s+)?([\w.\"`]+)", re.IGNORECASE)


def load_sql(data: bytes, filename: str) -> list[Section]:
    """One section per SQL statement; comments directly above are kept with it."""
    text = data.decode("utf-8", errors="replace")
    sections = []
    for stmt in (s.strip() for s in text.split(";")):
        if not stmt or all(l.strip().startswith("--") or not l.strip() for l in stmt.splitlines()):
            continue
        m = _SQL_NAME.search(stmt)
        name = m.group(1).strip('"`') if m else stmt.split()[0].upper()
        sections.append(Section(stmt + ";", {"filename": filename, "file_type": "sql", "section": name}))
    return sections


def load_text(data: bytes, filename: str) -> list[Section]:
    text = data.decode("utf-8", errors="replace").strip()
    return [Section(text, {"filename": filename, "file_type": "text", "section": "Full text"})] if text else []


LOADERS = {
    ".pdf": load_pdf,
    ".md": load_markdown,
    ".markdown": load_markdown,
    ".txt": load_text,
    ".csv": load_csv,
    ".sql": load_sql,
}


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def chunk_bytes(data: bytes, filename: str,
                chunk_size: int = settings.chunk_size,
                chunk_overlap: int = settings.chunk_overlap) -> list[Chunk]:
    """Load a file's bytes and return chunks ready for indexing."""
    ext = Path(filename).suffix.lower()
    if ext not in LOADERS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}")

    if not data:
        raise ValueError(f"{filename} is empty.")
    try:
        sections = LOADERS[ext](data, filename)
    except Exception as e:  # damaged, encrypted or mislabeled files
        hint = " It may be damaged or password-protected." if ext == ".pdf" else ""
        raise ValueError(f"Couldn't read {filename}.{hint} ({type(e).__name__})") from e

    chunks: list[Chunk] = []
    for section in sections:
        pieces = recursive_split(section.text, chunk_size, chunk_overlap)
        for i, piece in enumerate(pieces):
            meta = {**section.metadata, "chunk_index": i, "n_chars": len(piece)}
            meta.setdefault("page", 0)  # Chroma metadata must be scalar; 0 = n/a
            digest = hashlib.sha1(f"{filename}|{meta['section']}|{i}|{piece}".encode()).hexdigest()[:16]
            chunks.append(Chunk(id=f"{filename}::{digest}", text=piece, metadata=meta))
    return chunks


def chunk_file(path: str | Path, **kwargs) -> list[Chunk]:
    path = Path(path)
    return chunk_bytes(path.read_bytes(), path.name, **kwargs)


def iter_data_files(folder: str | Path) -> Iterable[Path]:
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS:
            yield p


if __name__ == "__main__":  # Quick CLI: python -m src.ingest [folder]
    import sys

    from .retriever import HybridRetriever

    folder = sys.argv[1] if len(sys.argv) > 1 else settings.data_dir
    retriever = HybridRetriever()
    for f in iter_data_files(folder):
        n = retriever.add_chunks(chunk_file(f))
        print(f"Indexed {f.name}: {n} chunks")
    print(f"Total chunks in index: {retriever.count()}")
