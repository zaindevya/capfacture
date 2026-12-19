"""Chorus Pro PPF Annuaire batch .txt chunking (SWE-ANN-001)."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.modules.cleaner.validators import validate_siren

MAX_LINES_PER_CHUNK = 5_000
MAX_BYTES_PER_CHUNK = 900 * 1024


class EmptyAnnuaireExportError(ValueError):
    """Raised when there are no valid SIRENs to export to Chorus Pro Annuaire."""

    def __init__(self) -> None:
        super().__init__("Aucun SIREN valide et actif à exporter vers l'Annuaire Chorus Pro.")
        self.http_status = 422


@dataclass(frozen=True, slots=True)
class AnnuaireChunk:
    """A single Chorus Pro Annuaire .txt export chunk."""

    filename: str
    content: bytes
    siren_count: int
    size_bytes: int


def chunk_sirens_for_annuaire(
    sirens: Iterable[str],
    *,
    max_lines: int = MAX_LINES_PER_CHUNK,
    max_bytes: int = MAX_BYTES_PER_CHUNK,
) -> list[AnnuaireChunk]:
    """Deduplicate valid 9-digit SIRENs and split into UTF-8 .txt chunks."""
    seen: set[str] = set()
    unique_valid: list[str] = []

    for raw in sirens:
        candidate = raw.strip()
        if candidate in seen:
            continue
        if validate_siren(candidate):
            seen.add(candidate)
            unique_valid.append(candidate)

    if not unique_valid:
        raise EmptyAnnuaireExportError()

    chunks: list[AnnuaireChunk] = []
    buffer = bytearray()
    line_count = 0
    part_index = 1

    for siren in unique_valid:
        line_bytes = f"{siren}\n".encode()
        if line_count > 0 and (
            line_count >= max_lines or len(buffer) + len(line_bytes) > max_bytes
        ):
            payload = bytes(buffer)
            chunks.append(
                AnnuaireChunk(
                    filename=f"annuaire_part_{part_index}.txt",
                    content=payload,
                    siren_count=line_count,
                    size_bytes=len(payload),
                )
            )
            part_index += 1
            buffer.clear()
            line_count = 0

        buffer.extend(line_bytes)
        line_count += 1

    if line_count > 0:
        payload = bytes(buffer)
        chunks.append(
            AnnuaireChunk(
                filename=f"annuaire_part_{part_index}.txt",
                content=payload,
                siren_count=line_count,
                size_bytes=len(payload),
            )
        )

    return chunks


def build_annuaire_zip(chunks: Sequence[AnnuaireChunk]) -> bytes:
    """Pack Annuaire .txt chunks into an in-memory ZIP archive."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for chunk in chunks:
            zf.writestr(chunk.filename, chunk.content)
    return buf.getvalue()
