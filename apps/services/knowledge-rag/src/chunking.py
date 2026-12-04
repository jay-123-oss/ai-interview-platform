"""Structure-aware, code-aware, and section-aware document chunking."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ChunkItem:
    chunk_index: int
    section: str
    chunk_type: str  # "prose" | "code" | "table"
    content: str
    parent_index: int | None = None
    metadata: dict = field(default_factory=dict)


def chunk_document(
    text: str,
    max_chars: int = 800,
    overlap_chars: int = 100,
) -> list[ChunkItem]:
    """Split text into structure-aware chunks preserving headings and code blocks."""
    if not text.strip():
        return []

    # Split out fenced code blocks first so code is never broken mid-block
    segments = re.split(r"(```[\s\S]*?```)", text)
    chunks: list[ChunkItem] = []
    current_section = "Overview"
    idx = 0

    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        if seg.startswith("```") and seg.endswith("```"):
            chunks.append(
                ChunkItem(
                    chunk_index=idx,
                    section=current_section,
                    chunk_type="code",
                    content=seg,
                )
            )
            idx += 1
            continue

        # Process prose by headings / paragraphs
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", seg) if p.strip()]
        buf = ""
        for para in paragraphs:
            if para.startswith("#") or (len(para) < 80 and para.endswith(":")):
                current_section = para.lstrip("# ").rstrip(":")
            if len(buf) + len(para) + 2 <= max_chars:
                buf = f"{buf}\n\n{para}".strip()
            else:
                if buf:
                    chunks.append(
                        ChunkItem(
                            chunk_index=idx,
                            section=current_section,
                            chunk_type="table" if "|" in buf and "---" in buf else "prose",
                            content=buf,
                        )
                    )
                    idx += 1
                overlap = buf[-overlap_chars:] if overlap_chars and buf else ""
                buf = f"{overlap}\n{para}".strip() if overlap else para
        if buf:
            chunks.append(
                ChunkItem(
                    chunk_index=idx,
                    section=current_section,
                    chunk_type="table" if "|" in buf and "---" in buf else "prose",
                    content=buf,
                )
            )
            idx += 1

    return chunks
