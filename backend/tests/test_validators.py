"""Offline unit tests for sanitization, Luhn/La Poste, and TVA (SWE-CLN-002, SWE-CLN-003)."""

from __future__ import annotations

import time

import pytest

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
    assert row_res.tva_valid is True
    assert row_res.tva_intra == "FR44732829320"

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
