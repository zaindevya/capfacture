"""Local export presets for accounting / invoicing tools (file formatting only).

Presets only reshape columns of the cleaned file for a manual import. Nothing is
connected to or transmitted to any Plateforme Agréée or third-party service.
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

import openpyxl

from app.db.models import CleanRow
from app.modules.cleaner.exporter import _neutralize_formula

ExportPreset = Literal["standard", "pennylane", "tiime", "sage_cegid"]
PRESET_NAMES: tuple[str, ...] = ("standard", "pennylane", "tiime", "sage_cegid")

_POSTAL_CITY_RE = re.compile(r"(\d{5})\s+([^\d,][^,]*)$")


@dataclass(frozen=True, slots=True)
class _PresetSpec:
    headers: tuple[str, ...]
    builder: Callable[[CleanRow], list[str]]
    delimiter: str
    encoding: str
    quote_all: bool
    text_columns: frozenset[int]


def _postal_and_city(row: CleanRow) -> tuple[str, str]:
    enriched = row.enriched_data or {}
    adresse = str(enriched.get("adresse") or "").strip()
    postal = str(enriched.get("raw_code_postal") or "").strip()
    city = ""
    match = _POSTAL_CITY_RE.search(adresse)
    if match:
        postal = postal or match.group(1)
        city = match.group(2).strip()
    return postal, city


def _common(row: CleanRow) -> dict[str, str]:
    enriched = row.enriched_data or {}
    postal, city = _postal_and_city(row)
    return {
        "nom": str(enriched.get("raison_sociale") or ""),
        "siren": (row.matched_siren or "").strip(),
        "siret": str(enriched.get("siret") or ""),
        "tva": str(enriched.get("tva_intra") or ""),
        "adresse": str(enriched.get("adresse") or ""),
        "cp": postal,
        "ville": city,
        "pa": str(enriched.get("pa_status") or ""),
    }


def _pennylane(row: CleanRow) -> list[str]:
    c = _common(row)
    return [c["nom"], "", c["siret"], c["tva"], c["adresse"], c["cp"], c["ville"], "FR"]


def _tiime(row: CleanRow) -> list[str]:
    c = _common(row)
    return [c["nom"], c["siren"], c["siret"], c["tva"], c["adresse"], c["cp"], c["ville"], "FR"]


def _sage_cegid(row: CleanRow) -> list[str]:
    c = _common(row)
    return [c["nom"], c["siren"], c["siret"], c["tva"], c["cp"], c["ville"], c["pa"]]


_SPECS: dict[str, _PresetSpec] = {
    "pennylane": _PresetSpec(
        headers=(
            "Dénomination",
            "Numéro de compte",
            "SIRET",
            "Numéro de TVA intracommunautaire",
            "Adresse",
            "Code postal",
            "Ville",
            "Pays",
        ),
        builder=_pennylane,
        delimiter=";",
        encoding="utf-8",
        quote_all=False,
        text_columns=frozenset({2, 5}),
    ),
    "tiime": _PresetSpec(
        # Tiime imposes its own downloadable template ("Modèle_import_client.csv"):
        # headers must be checked against it before a real import.
        headers=(
            "Nom",
            "SIREN",
            "SIRET",
            "N° TVA intracommunautaire",
            "Adresse",
            "Code postal",
            "Ville",
            "Pays",
        ),
        builder=_tiime,
        delimiter=";",
        encoding="utf-8",
        quote_all=False,
        text_columns=frozenset({1, 2, 5}),
    ),
    "sage_cegid": _PresetSpec(
        headers=(
            "Raison sociale",
            "SIREN",
            "SIRET",
            "TVA intracommunautaire",
            "Code postal",
            "Ville",
            "Statut PA",
        ),
        builder=_sage_cegid,
        delimiter=";",
        encoding="utf-8-sig",
        quote_all=True,
        text_columns=frozenset({1, 2, 4}),
    ),
}


def _safe_cells(values: list[str]) -> list[str]:
    return [_neutralize_formula(v) for v in values]


def preset_headers(preset: str) -> tuple[str, ...]:
    return _SPECS[preset].headers


def export_preset_csv(rows: Sequence[CleanRow], preset: str) -> bytes:
    """Export cleaned rows as an import-ready CSV for the chosen preset."""
    spec = _SPECS[preset]
    buf = io.StringIO()
    writer = csv.writer(
        buf,
        delimiter=spec.delimiter,
        lineterminator="\n",
        quoting=csv.QUOTE_ALL if spec.quote_all else csv.QUOTE_MINIMAL,
    )
    writer.writerow(spec.headers)
    for row in rows:
        writer.writerow(_safe_cells(spec.builder(row)))
    return buf.getvalue().encode(spec.encoding)


def export_preset_xlsx(rows: Sequence[CleanRow], preset: str) -> bytes:
    """Export an .xlsx where identifier columns are real text (leading zeros kept)."""
    spec = _SPECS[preset]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Clients"
    ws.append(list(spec.headers))
    for row in rows:
        ws.append(_safe_cells(spec.builder(row)))
    for r in range(2, ws.max_row + 1):
        for col in spec.text_columns:
            cell = ws.cell(row=r, column=col + 1)
            cell.number_format = "@"
            cell.data_type = "s"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
