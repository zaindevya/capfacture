"""Export generators (CSV, XLSX, Annuaire ZIP) and Chorus Pro result importer."""

from __future__ import annotations

import csv
import io
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

import openpyxl

from app.db.models import CleanRow
from app.modules.cleaner.annuaire import build_annuaire_zip, chunk_sirens_for_annuaire
from app.modules.cleaner.sniffer import (
    IngestionError,
    _normalize_header,
    detect_delimiter,
    detect_encoding,
)
from app.modules.cleaner.validators import TVA_THEORETICAL_NOTE_FR, validate_siren

_ADDED_COLUMNS = (
    "matched_siren",
    "siret_nettoye",
    "tva_intra",
    "tva_statut",
    "note_tva",
    "raison_sociale_officielle",
    "adresse_officielle",
    "statut_preflight",
    "pa_status",
    "pa_routing_id",
)


_FORMULA_TRIGGERS = ("=", "+", "-", "@", "\t", "\r")


def _neutralize_formula(value: str) -> str:
    """Prefix spreadsheet-formula triggers so Excel/LibreOffice never evaluate user cells."""
    if value.startswith(_FORMULA_TRIGGERS):
        return "'" + value
    return value


def _row_to_export_dict(row: CleanRow, raw_headers: list[str]) -> list[str]:
    raw = row.raw_data or {}
    enriched = row.enriched_data or {}
    tva_intra = str(enriched.get("tva_intra") or "")
    is_theoretical = bool(
        enriched.get("tva_computed")
        or enriched.get("tva_status") == "CALCULATED_THEORETICAL"
        or enriched.get("tva_source") == "CALCULATED"
    )
    if is_theoretical:
        tva_statut = "CALCULATED_THEORETICAL"
    else:
        tva_statut = str(
            enriched.get("tva_status")
            or ("USER_VALID" if enriched.get("tva_valid") is True else "")
        )
    note_tva = TVA_THEORETICAL_NOTE_FR if (is_theoretical and tva_intra) else ""

    base = [_neutralize_formula(str(raw.get(h, "") or "")) for h in raw_headers]
    extra = [
        (row.matched_siren or "").strip(),
        str(enriched.get("siret") or ""),
        tva_intra,
        tva_statut,
        note_tva,
        _neutralize_formula(str(enriched.get("raison_sociale") or "")),
        _neutralize_formula(str(enriched.get("adresse") or "")),
        row.status,
        str(enriched.get("pa_status") or ""),
        str(enriched.get("pa_routing_id") or ""),
    ]
    return base + extra


def export_rows_to_csv(rows: Sequence[CleanRow]) -> bytes:
    """Export cleaned rows as UTF-8-BOM semicolon-delimited CSV."""
    raw_headers = list(rows[0].raw_data.keys()) if rows else []
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\n")
    writer.writerow(raw_headers + list(_ADDED_COLUMNS))
    for row in rows:
        writer.writerow(_row_to_export_dict(row, raw_headers))
    return buf.getvalue().encode("utf-8-sig")


def export_rows_to_xlsx(rows: Sequence[CleanRow]) -> bytes:
    """Export cleaned rows as an Excel .xlsx workbook."""
    raw_headers = list(rows[0].raw_data.keys()) if rows else []
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Clients_Nettoyes"
    ws.append(raw_headers + list(_ADDED_COLUMNS))
    for row in rows:
        ws.append(_row_to_export_dict(row, raw_headers))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@dataclass(frozen=True, slots=True)
class AnnuaireExportResult:
    """Chorus Pro Annuaire ZIP payload with strict inclusion/exclusion telemetry."""

    zip_bytes: bytes
    included_row_count: int
    included_siren_count: int
    excluded_row_count: int
    excluded_by_status: dict[str, int]


def build_annuaire_export(rows: Sequence[CleanRow]) -> AnnuaireExportResult:
    """Export ONLY confirmed active entities (status == 'VALID') to Chorus Pro Annuaire ZIP."""
    eligible_sirens: list[str] = []
    excluded_counts: Counter[str] = Counter()

    for row in rows:
        candidate = (row.matched_siren or "").strip()
        if row.status == "VALID" and candidate and validate_siren(candidate):
            eligible_sirens.append(candidate)
        else:
            excluded_counts[row.status or "UNKNOWN"] += 1

    chunks = chunk_sirens_for_annuaire(eligible_sirens)
    return AnnuaireExportResult(
        zip_bytes=build_annuaire_zip(chunks),
        included_row_count=len(eligible_sirens),
        included_siren_count=sum(c.siren_count for c in chunks),
        excluded_row_count=sum(excluded_counts.values()),
        excluded_by_status=dict(excluded_counts),
    )


def export_rows_to_annuaire_zip(rows: Sequence[CleanRow]) -> bytes:
    """Export confirmed active 9-digit SIRENs as a ZIP of Chorus Pro Annuaire .txt chunks."""
    return build_annuaire_export(rows).zip_bytes


def parse_chorus_pro_import(data: bytes) -> dict[str, tuple[str, str | None]]:
    """Parse a Chorus Pro Annuaire result CSV/TXT and index by 9-digit SIREN."""
    if not data:
        raise IngestionError("Le fichier Chorus Pro fourni est vide.", http_status=400)

    encoding = detect_encoding(data)
    text = data.decode(encoding)
    delimiter = detect_delimiter(text)
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise IngestionError("En-têtes introuvables dans le fichier Chorus Pro.", http_status=400)

    norm_map = {_normalize_header(h): h for h in reader.fieldnames if h}
    siren_col = next(
        (norm_map[k] for k in norm_map if k == "siren" or "siren" in k),
        None,
    )
    if siren_col is None:
        raise IngestionError(
            "Colonne SIREN introuvable dans le fichier Chorus Pro fourni.",
            http_status=400,
        )

    status_col = next(
        (
            norm_map[k]
            for k in norm_map
            if any(tok in k for tok in ("statut", "status", "etat", "pa"))
        ),
        None,
    )
    routing_col = next(
        (
            norm_map[k]
            for k in norm_map
            if any(tok in k for tok in ("routing", "routage", "identifiant", "adresse", "pa id"))
        ),
        None,
    )

    mapping: dict[str, tuple[str, str | None]] = {}
    for record in reader:
        raw_siren = (record.get(siren_col) or "").strip()
        digits = "".join(ch for ch in raw_siren if ch.isdigit())
        if len(digits) == 9:
            pa_status = (
                (record.get(status_col) or "REGISTERED").strip() if status_col else "REGISTERED"
            )
            pa_routing_id = (record.get(routing_col) or "").strip() or None if routing_col else None
            mapping[digits] = (pa_status, pa_routing_id)

    return mapping
