"""Local deterministic pre-flight pipeline and summary statistics (SWE-CLN-001..004)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

from app.modules.cleaner.sniffer import IngestionResult
from app.modules.cleaner.validators import validate_row


def _cell(row: dict[str, Any], col_name: str | None) -> str | None:
    if not col_name:
        return None
    val = row.get(col_name)
    return str(val) if val is not None else None


def prepare_local_rows(
    ingestion: IngestionResult,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Run 100% local validation, duplicate detection, and offline TVA on all ingested rows."""
    mapping = ingestion.column_mapping
    raw_dicts = ingestion.dataframe.to_dicts()

    validations = [
        validate_row(
            siren=_cell(raw, mapping.siren),
            siret=_cell(raw, mapping.siret),
            tva=_cell(raw, mapping.tva),
        )
        for raw in raw_dicts
    ]

    siren_counts = Counter(
        v.siren
        for v in validations
        if v.siren_valid
        and not v.route_to_fuzzy
        and "SIREN_SIRET_MISMATCH" not in v.flags
        and v.siren
    )

    prepared: list[dict[str, Any]] = []
    for idx, (raw, val) in enumerate(zip(raw_dicts, validations, strict=True)):
        flags = list(val.flags)
        matched_siren: str | None = None

        if val.route_to_fuzzy:
            status = "APPROXIMATE_SIRET"
        elif "SIREN_SIRET_MISMATCH" in flags:
            status = "SIREN_SIRET_MISMATCH"
        elif val.siren_valid and val.siren:
            matched_siren = val.siren
            status = "PENDING_DINUM"
            if siren_counts[val.siren] > 1:
                flags.append("DUPLICATE_SIREN")
        elif "INVALID_SIRET" in flags:
            status = "INVALID_SIRET"
        elif "INVALID_SIREN" in flags:
            status = "INVALID_SIREN"
        else:
            status = "MISSING_SIREN"

        enriched_data: dict[str, Any] = {
            "siren": val.siren,
            "siret": val.siret,
            "tva_intra": val.tva_intra,
            "tva_valid": val.tva_valid,
            "tva_computed": val.tva_computed,
            "tva_source": val.tva_source,
            "tva_status": val.tva_status,
            "flags": flags,
            "route_to_fuzzy": val.route_to_fuzzy,
            "surviving_prefix": val.surviving_prefix,
            "raw_name": _cell(raw, mapping.raison_sociale),
            "raw_address": _cell(raw, mapping.adresse),
            "raw_code_postal": _cell(raw, mapping.code_postal),
            "raison_sociale": _cell(raw, mapping.raison_sociale),
            "adresse": _cell(raw, mapping.adresse),
            "dinum_enriched": False,
            "confidence_score": None,
            "pa_status": None,
            "pa_routing_id": None,
        }

        prepared.append(
            {
                "row_index": idx,
                "matched_siren": matched_siren,
                "raw_data": raw,
                "enriched_data": enriched_data,
                "status": status,
            }
        )

    summary = compute_summary_stats(prepared)
    return prepared, summary


def compute_summary_stats(rows: Sequence[Any]) -> dict[str, int]:
    """Compute aggregate pre-flight counters from prepared dicts or CleanRow ORM objects."""
    stats = {
        "total_rows": len(rows),
        "valid_local_siren": 0,
        "invalid_siren": 0,
        "approximate_siret": 0,
        "missing_siren": 0,
        "duplicate_siren": 0,
        "tva_computed": 0,
        "invalid_tva": 0,
        "dinum_enriched": 0,
        "valid_active": 0,
        "fuzzy_matched": 0,
        "closed_entities": 0,
        "non_diffusible": 0,
        "not_found_or_non_diffusible": 0,
        "unresolved": 0,
        "dinum_unavailable": 0,
        "siren_siret_mismatch": 0,
        "ambiguous_match": 0,
        "establishment_closed": 0,
        "establishment_not_found": 0,
    }

    for row in rows:
        if isinstance(row, dict):
            status = row.get("status", "")
            enriched = row.get("enriched_data") or {}
        else:
            status = row.status
            enriched = row.enriched_data or {}

        flags = enriched.get("flags") or []
        if status == "APPROXIMATE_SIRET" or "APPROXIMATE_SIRET" in flags:
            stats["approximate_siret"] += 1
        if status in {"INVALID_SIREN", "INVALID_SIRET"}:
            stats["invalid_siren"] += 1
        if status == "MISSING_SIREN":
            stats["missing_siren"] += 1
        if "DUPLICATE_SIREN" in flags:
            stats["duplicate_siren"] += 1
        if enriched.get("tva_computed"):
            stats["tva_computed"] += 1
        if "INVALID_TVA" in flags or "TVA_SIREN_MISMATCH" in flags:
            stats["invalid_tva"] += 1
        if enriched.get("dinum_enriched"):
            stats["dinum_enriched"] += 1
        if status == "PENDING_DINUM" or (
            status
            in {
                "VALID",
                "CLOSED_ENTITY",
                "[NON-DIFFUSIBLE]",
                "NOT_FOUND_OR_NON_DIFFUSIBLE",
                "ESTABLISHMENT_CLOSED",
                "ESTABLISHMENT_NOT_FOUND",
            }
            and not enriched.get("confidence_score")
        ):
            stats["valid_local_siren"] += 1

        if status == "VALID":
            stats["valid_active"] += 1
        elif status == "FUZZY_MATCH":
            stats["fuzzy_matched"] += 1
        elif status == "CLOSED_ENTITY":
            stats["closed_entities"] += 1
        elif status == "[NON-DIFFUSIBLE]":
            stats["non_diffusible"] += 1
        elif status == "NOT_FOUND_OR_NON_DIFFUSIBLE":
            stats["not_found_or_non_diffusible"] += 1
        elif status == "UNRESOLVED":
            stats["unresolved"] += 1
        elif status == "DINUM_UNAVAILABLE":
            stats["dinum_unavailable"] += 1
        elif status == "SIREN_SIRET_MISMATCH":
            stats["siren_siret_mismatch"] += 1
        elif status == "AMBIGUOUS_MATCH":
            stats["ambiguous_match"] += 1
        elif status == "ESTABLISHMENT_CLOSED":
            stats["establishment_closed"] += 1
        elif status == "ESTABLISHMENT_NOT_FOUND":
            stats["establishment_not_found"] += 1

    return stats
