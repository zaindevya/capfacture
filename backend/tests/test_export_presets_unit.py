"""Offline unit tests for accounting-tool export presets."""

from __future__ import annotations

import csv
import io

import openpyxl
import pytest

from app.db.models import CleanRow
from app.modules.cleaner.presets import (
    PRESET_NAMES,
    export_preset_csv,
    export_preset_xlsx,
    preset_headers,
)

PRESETS = [p for p in PRESET_NAMES if p != "standard"]


def _row(siren: str = "012345678", name: str = "ACME SAS", address: str | None = None) -> CleanRow:
    return CleanRow(
        row_index=0,
        status="VALID",
        matched_siren=siren,
        raw_data={"Client": name},
        enriched_data={
            "siret": siren + "00012",
            "raison_sociale": name,
            "adresse": address or "12 RUE DE LA PAIX 75002 PARIS",
            "tva_intra": "FR12" + siren,
            "pa_status": "REGISTERED",
        },
    )


def _parse(data: bytes, preset: str) -> list[list[str]]:
    text = data.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text), delimiter=";"))


@pytest.mark.swe("SWE-EXP-001")
@pytest.mark.parametrize("preset", PRESETS)
def test_headers_and_utf8(preset: str) -> None:
    data = export_preset_csv([_row(name="Société Générée é")], preset)
    rows = _parse(data, preset)
    assert tuple(rows[0]) == preset_headers(preset)
    assert "Société Générée é" in rows[1]
    if preset == "sage_cegid":
        assert data.startswith(b"\xef\xbb\xbf")
    else:
        assert not data.startswith(b"\xef\xbb\xbf")
        data.decode("utf-8")


@pytest.mark.swe("SWE-EXP-001")
def test_sage_cegid_columns() -> None:
    headers = preset_headers("sage_cegid")
    for expected in (
        "Raison sociale",
        "SIREN",
        "SIRET",
        "TVA intracommunautaire",
        "Code postal",
        "Ville",
        "Statut PA",
    ):
        assert expected in headers
    rows = _parse(export_preset_csv([_row()], "sage_cegid"), "sage_cegid")
    rec = dict(zip(rows[0], rows[1], strict=True))
    assert rec["Code postal"] == "75002"
    assert rec["Ville"] == "PARIS"
    assert rec["Statut PA"] == "REGISTERED"


@pytest.mark.swe("SWE-EXP-001")
@pytest.mark.parametrize("preset", PRESETS)
def test_leading_zero_preserved_csv_and_xlsx(preset: str) -> None:
    csv_rows = _parse(export_preset_csv([_row()], preset), preset)
    assert any(cell.startswith("0123456780") or cell == "012345678" for cell in csv_rows[1])

    wb = openpyxl.load_workbook(io.BytesIO(export_preset_xlsx([_row()], preset)))
    ws = wb.active
    values = [c.value for c in ws[2]]
    assert any(v == "01234567800012" for v in values)
    siret_cell = next(c for c in ws[2] if c.value == "01234567800012")
    assert siret_cell.data_type == "s"
    assert siret_cell.number_format == "@"


@pytest.mark.swe("SWE-EXP-001")
@pytest.mark.parametrize("preset", PRESETS)
def test_formula_injection_neutralized(preset: str) -> None:
    evil = _row(name='=HYPERLINK("http://x")', address="-2+3 RUE X 75001 PARIS")
    rows = _parse(export_preset_csv([evil], preset), preset)
    assert rows[1][0].startswith("'=")
    assert not any(cell.startswith(("=", "+", "@")) for cell in rows[1])

    ws = openpyxl.load_workbook(io.BytesIO(export_preset_xlsx([evil], preset))).active
    assert str(ws["A2"].value).startswith("'=")
    assert ws["A2"].data_type == "s"
