"""Offline unit tests for sanitization, Luhn/La Poste, and TVA (SWE-CLN-002, SWE-CLN-003)."""

from __future__ import annotations

import time

import pytest

from app.modules.cleaner.pipeline import prepare_local_rows
from app.modules.cleaner.sniffer import ColumnMapping, IngestionResult
from app.modules.cleaner.validators import (
    compute_french_tva,
    is_scientific_notation,
    luhn_checksum_valid,
    sanitize_siren,
    sanitize_siret,
    validate_french_tva,
    validate_row,
    validate_siren,
    validate_siret,
)


@pytest.mark.swe("SWE-CLN-002")
def test_scientific_notation_siret_routed_to_fuzzy() -> None:
    """Excel scientific-notation SIRET is converted, flagged, and routed to fuzzy."""
    assert is_scientific_notation("7,32829E+13")
    res = sanitize_siret("7,32829E+13")
    assert res.is_approximate is True
    assert res.flag == "APPROXIMATE_SIRET"
    assert res.route_to_fuzzy is True
    assert res.surviving_prefix == "732829"
    assert res.normalized is not None
    assert len(res.normalized) == 14

    row_res = validate_row(siret="7,32829E+13")
    assert row_res.route_to_fuzzy is True
    assert "APPROXIMATE_SIRET" in row_res.flags
    assert row_res.siret_valid is False


@pytest.mark.swe("SWE-CLN-002")
def test_leading_zero_padding_and_separator_stripping() -> None:
    """Stripped leading zeros and whitespace/hyphens are normalized cleanly."""
    siren = sanitize_siren("55203253")
    assert siren.normalized == "055203253"

    spaced = sanitize_siret("732 829 320-00074")
    assert spaced.normalized == "73282932000074"

    float_artifact = sanitize_siren("732829320.0")
    assert float_artifact.normalized == "732829320"


@pytest.mark.swe("SWE-CLN-003")
def test_luhn_and_la_poste_exception() -> None:
    """Standard Luhn, La Poste mod-5 branches, and La Poste head office 35600000000048."""
    assert luhn_checksum_valid("732829320") is True
    assert validate_siren("732829320") is True
    assert validate_siren("123456789") is False

    # La Poste head office: Luhn valid (sum 30), digit sum 26 (fails mod-5) -> MUST pass
    assert validate_siret("35600000000048") is True

    # La Poste branch: digit sum = 3+5+6+1+5 = 20 (% 5 == 0), fails standard Luhn -> MUST pass
    assert luhn_checksum_valid("35600000000015") is False
    assert validate_siret("35600000000015") is True

    # La Poste branch with digit sum 21 (% 5 != 0) -> MUST fail
    assert validate_siret("35600000000016") is False


@pytest.mark.swe("SWE-CLN-003")
def test_french_tva_validation_and_offline_computation() -> None:
    """French TVA regex (excluding O/I), key check, and offline computation."""
    assert validate_french_tva("FR44732829320") is True
    assert validate_french_tva("FR 44 732 829 320") is True
    assert validate_french_tva("FRO1732829320") is False  # 'O' excluded
    assert validate_french_tva("FRI1732829320") is False  # 'I' excluded
    assert validate_french_tva("FR00732829320") is False  # wrong key

    assert compute_french_tva("732829320") == "FR44732829320"

    row_res = validate_row(siren="732829320", tva="")
    assert row_res.siren_valid is True
    assert row_res.tva_computed is True
    assert row_res.tva_valid is None
    assert row_res.tva_source == "CALCULATED"
    assert row_res.tva_status == "CALCULATED_THEORETICAL"
    assert row_res.tva_intra == "FR44732829320"

    user_res = validate_row(siren="732829320", tva="FR44732829320")
    assert user_res.tva_valid is True
    assert user_res.tva_computed is False
    assert user_res.tva_source == "USER"
    assert user_res.tva_status == "USER_VALID"

    other_tva = compute_french_tva("356000000")
    mismatch_res = validate_row(siren="732829320", tva=other_tva)
    assert mismatch_res.siren_valid is True
    assert mismatch_res.tva_valid is False
    assert "TVA_SIREN_MISMATCH" in mismatch_res.flags


@pytest.mark.swe("SWE-CLN-002")
def test_sanitize_and_validate_performance() -> None:
    """Sanitizing <= 200 ms and validating <= 50 ms per 1,000 rows."""
    t0 = time.perf_counter()
    for _ in range(1_000):
        sanitize_siren("55203251")
    sanitize_elapsed = time.perf_counter() - t0
    assert sanitize_elapsed <= 0.2

    t1 = time.perf_counter()
    for _ in range(1_000):
        validate_siren("732829320")
    validate_elapsed = time.perf_counter() - t1
    assert validate_elapsed <= 0.05


@pytest.mark.swe("SWE-CLN-002")
def test_decimal_sanitizer_strips_only_trailing_zeros_and_rejects_nonzero_decimal() -> None:
    """Strip .0/.00 from Excel float-exported integers, but reject non-zero decimals."""
    assert sanitize_siren("732829320.0").normalized == "732829320"
    assert sanitize_siren("732829320.00").normalized == "732829320"
    assert sanitize_siren("55203253.0").normalized == "055203253"

    for raw in ("12345678.9", "12345678,9"):
        san = sanitize_siren(raw)
        assert san.normalized != "123456789"
        row = validate_row(siren=raw)
        assert row.siren_valid is False
        assert "INVALID_SIREN" in row.flags


@pytest.mark.swe("SWE-CLN-003")
def test_siren_siret_mismatch_flagged_and_not_auto_trusted() -> None:
    """Conflicting SIREN and SIRET must flag SIREN_SIRET_MISMATCH without auto-computing TVA."""
    import polars as pl

    row_res = validate_row(siren="732829320", siret="35600000000048")
    assert "SIREN_SIRET_MISMATCH" in row_res.flags
    assert row_res.tva_intra is None
    assert row_res.tva_computed is False

    ingestion = IngestionResult(
        dataframe=pl.DataFrame({"siren": ["732829320"], "siret": ["35600000000048"]}),
        file_format="csv",
        encoding="utf-8",
        delimiter=";",
        row_count=1,
        column_mapping=ColumnMapping(siren="siren", siret="siret"),
    )
    prepared, summary = prepare_local_rows(ingestion)
    assert prepared[0]["status"] == "SIREN_SIRET_MISMATCH"
    assert prepared[0]["matched_siren"] is None
    assert summary["siren_siret_mismatch"] == 1
