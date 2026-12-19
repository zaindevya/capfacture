"""Offline unit tests for Chorus Pro Annuaire .txt chunking (SWE-ANN-001)."""

from __future__ import annotations

import io
import zipfile

import pytest

from app.db.models import CleanRow
from app.modules.cleaner.annuaire import (
    MAX_BYTES_PER_CHUNK,
    MAX_LINES_PER_CHUNK,
    EmptyAnnuaireExportError,
    build_annuaire_zip,
    chunk_sirens_for_annuaire,
)
from app.modules.cleaner.exporter import build_annuaire_export, export_rows_to_csv
from app.modules.cleaner.validators import TVA_THEORETICAL_NOTE_FR


def _generate_valid_sirens(count: int) -> list[str]:
    """Generate `count` distinct Luhn-valid 9-digit SIRENs deterministically."""
    sirens: list[str] = []
    for base in range(10_000_000, 10_000_000 + count):
        prefix = f"{base:08d}"
        # Compute Luhn check digit for 9-digit SIREN
        total = 0
        for idx, ch in enumerate(reversed(prefix)):
            d = int(ch)
            if idx % 2 == 0:
                d *= 2
                if d > 9:
                    d -= 9
            total += d
        check_digit = (10 - (total % 10)) % 10
        sirens.append(f"{prefix}{check_digit}")
    return sirens


@pytest.mark.swe("SWE-ANN-001")
def test_chunk_120k_sirens_into_24_files() -> None:
    """120,000 unique valid SIRENs produce 24 .txt chunks <= 5,000 lines and <= 900 KB each."""
    sirens = _generate_valid_sirens(120_000)
    chunks = chunk_sirens_for_annuaire(sirens)

    assert len(chunks) == 24
    all_exported: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        assert chunk.filename == f"annuaire_part_{idx}.txt"
        assert chunk.siren_count <= MAX_LINES_PER_CHUNK
        assert chunk.size_bytes <= MAX_BYTES_PER_CHUNK
        lines = chunk.content.decode("utf-8").splitlines()
        assert len(lines) == chunk.siren_count
        all_exported.extend(lines)

    assert len(all_exported) == 120_000
    assert len(set(all_exported)) == 120_000


@pytest.mark.swe("SWE-ANN-001")
def test_deduplication_and_byte_cap_enforcement() -> None:
    """Duplicates and invalid SIRENs are excluded; byte cap splits chunks even below line cap."""
    sirens = ["732829320", "732829320", "123456789", "356000000", "055203251"]
    chunks = chunk_sirens_for_annuaire(sirens, max_lines=5000, max_bytes=20)

    assert len(chunks) == 2
    assert chunks[0].siren_count == 2
    assert chunks[1].siren_count == 1
    for chunk in chunks:
        assert chunk.size_bytes <= 20


@pytest.mark.swe("SWE-ANN-001")
def test_empty_annuaire_export_raises_422() -> None:
    """Zero valid SIRENs raises EmptyAnnuaireExportError with HTTP 422 and French message."""
    with pytest.raises(EmptyAnnuaireExportError) as exc_info:
        chunk_sirens_for_annuaire(["123456789", "invalid", ""])
    assert exc_info.value.http_status == 422
    assert "Aucun SIREN valide" in str(exc_info.value)


@pytest.mark.swe("SWE-ANN-001")
def test_build_annuaire_zip() -> None:
    """ZIP archive contains all generated .txt chunk files."""
    chunks = chunk_sirens_for_annuaire(["732829320", "356000000"])
    zip_bytes = build_annuaire_zip(chunks)
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        assert zf.namelist() == ["annuaire_part_1.txt"]
        content = zf.read("annuaire_part_1.txt").decode("utf-8").splitlines()
        assert content == ["732829320", "356000000"]


@pytest.mark.swe("SWE-ANN-001")
def test_annuaire_export_strictly_includes_only_valid_active_entities() -> None:
    """Annuaire export includes ONLY status=='VALID' and excludes all unconfirmed/closed rows."""
    import uuid

    job_id = uuid.uuid4()
    statuses = [
        ("VALID", "732829320"),
        ("CLOSED_ENTITY", "356000000"),
        ("[NON-DIFFUSIBLE]", "552032534"),
        ("NOT_FOUND_OR_NON_DIFFUSIBLE", "443061841"),
        ("DINUM_UNAVAILABLE", "410409460"),
        ("AMBIGUOUS_MATCH", None),
        ("ESTABLISHMENT_CLOSED", "380129866"),
        ("ESTABLISHMENT_NOT_FOUND", "542065479"),
        ("FUZZY_MATCH", "552081317"),
        ("SIREN_SIRET_MISMATCH", None),
    ]
    rows = [
        CleanRow(
            job_id=job_id,
            row_index=idx,
            matched_siren=siren,
            raw_data={"siren": siren or ""},
            enriched_data={
                "tva_intra": "FR44732829320" if st == "VALID" else None,
                "tva_computed": st == "VALID",
                "tva_source": "CALCULATED" if st == "VALID" else None,
                "tva_status": "CALCULATED_THEORETICAL" if st == "VALID" else None,
            },
            status=st,
        )
        for idx, (st, siren) in enumerate(statuses)
    ]

    res = build_annuaire_export(rows)
    assert res.included_row_count == 1
    assert res.included_siren_count == 1
    assert res.excluded_row_count == 9
    assert res.excluded_by_status["[NON-DIFFUSIBLE]"] == 1
    assert res.excluded_by_status["NOT_FOUND_OR_NON_DIFFUSIBLE"] == 1
    assert res.excluded_by_status["DINUM_UNAVAILABLE"] == 1
    assert res.excluded_by_status["AMBIGUOUS_MATCH"] == 1

    with zipfile.ZipFile(io.BytesIO(res.zip_bytes), "r") as zf:
        exported = zf.read("annuaire_part_1.txt").decode("utf-8").splitlines()
    assert exported == ["732829320"]

    csv_text = export_rows_to_csv(rows[:2]).decode("utf-8-sig")
    assert "CALCULATED_THEORETICAL" in csv_text
    assert TVA_THEORETICAL_NOTE_FR in csv_text
