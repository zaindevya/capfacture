"""Identifier sanitization, Luhn/La Poste checksums, and French TVA (SWE-CLN-002, SWE-CLN-003)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Literal

SCIENTIFIC_NOTATION_RE = re.compile(r"^\d+[.,]\d+[eE]\+\d+$")
LA_POSTE_SIREN = "356000000"
LA_POSTE_HEAD_OFFICE_SIRET = "35600000000048"
FRENCH_TVA_RE = re.compile(r"^FR[0-9A-HJ-NP-Z]{2}\d{9}$")

_TRAILING_DOT_ZERO_RE = re.compile(r"^(\d+)[.,]0+$")
_WHITESPACE_HYPHEN_RE = re.compile(r"[\s\-\u00a0]+")

TVA_THEORETICAL_NOTE_FR = (
    "TVA théorique calculée depuis le SIREN "
    "(non applicable en cas de franchise en base de TVA ou entité non assujettie)"
)


@dataclass(frozen=True, slots=True)
class SanitizedIdentifier:
    """Result of sanitizing a raw SIREN or SIRET string."""

    raw: str | None
    normalized: str | None
    is_approximate: bool = False
    flag: str | None = None
    surviving_prefix: str | None = None
    route_to_fuzzy: bool = False


@dataclass(slots=True)
class RowValidationResult:
    """Result of validating and enriching a single row's identifiers locally."""

    siren: str | None = None
    siret: str | None = None
    tva_intra: str | None = None
    siren_valid: bool = False
    siret_valid: bool = False
    tva_valid: bool | None = None
    tva_computed: bool = False
    tva_source: Literal["USER", "CALCULATED"] | None = None
    tva_status: (
        Literal["USER_VALID", "CALCULATED_THEORETICAL", "INVALID", "SIREN_MISMATCH"] | None
    ) = None
    route_to_fuzzy: bool = False
    surviving_prefix: str | None = None
    flags: list[str] = field(default_factory=list)


def is_scientific_notation(value: str) -> bool:
    """Return True if value matches Excel scientific-notation format (e.g., 7,32829E+13)."""
    return bool(SCIENTIFIC_NOTATION_RE.match(value.strip()))


def sanitize_identifier(
    value: str | None,
    *,
    expected_length: Literal[9, 14],
) -> SanitizedIdentifier:
    """Sanitize a raw SIREN (9) or SIRET (14), handling scientific notation and zero-padding."""
    if value is None:
        return SanitizedIdentifier(raw=None, normalized=None)

    stripped = value.strip()
    if not stripped:
        return SanitizedIdentifier(raw=value, normalized=None)

    compact = _WHITESPACE_HYPHEN_RE.sub("", stripped)

    if is_scientific_notation(compact):
        normalized_sci = compact.replace(",", ".")
        mantissa_part = normalized_sci.split("e", maxsplit=1)[0].split("E", maxsplit=1)[0]
        surviving_prefix = mantissa_part.replace(".", "")
        try:
            int_val = int(Decimal(normalized_sci))
        except (InvalidOperation, ValueError):
            return SanitizedIdentifier(raw=value, normalized=None)

        padded = str(int_val).zfill(expected_length)
        return SanitizedIdentifier(
            raw=value,
            normalized=padded,
            is_approximate=True,
            flag="APPROXIMATE_SIRET",
            surviving_prefix=surviving_prefix,
            route_to_fuzzy=True,
        )

    # Strip trailing ".0" or ",0" float artifacts ONLY; never strip non-zero decimals
    dot_zero_match = _TRAILING_DOT_ZERO_RE.match(compact)
    if dot_zero_match:
        compact = dot_zero_match.group(1)

    if compact.isdigit() and 1 <= len(compact) <= expected_length:
        return SanitizedIdentifier(raw=value, normalized=compact.zfill(expected_length))

    return SanitizedIdentifier(raw=value, normalized=compact)


def sanitize_siren(value: str | None) -> SanitizedIdentifier:
    """Sanitize a raw 9-digit SIREN."""
    return sanitize_identifier(value, expected_length=9)


def sanitize_siret(value: str | None) -> SanitizedIdentifier:
    """Sanitize a raw 14-digit SIRET."""
    return sanitize_identifier(value, expected_length=14)


def luhn_checksum_valid(digits: str) -> bool:
    """Validate a digit string using the standard Luhn mod-10 algorithm."""
    if not digits or not digits.isdigit():
        return False

    total = 0
    for idx, ch in enumerate(reversed(digits)):
        d = int(ch)
        if idx % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def validate_siren(siren: str) -> bool:
    """Validate a 9-digit SIREN using Luhn mod-10."""
    return len(siren) == 9 and siren.isdigit() and luhn_checksum_valid(siren)


def validate_siret(siret: str) -> bool:
    """Validate a 14-digit SIRET using Luhn mod-10 with the La Poste mod-5 exception."""
    if len(siret) != 14 or not siret.isdigit():
        return False

    if siret.startswith(LA_POSTE_SIREN) and siret != LA_POSTE_HEAD_OFFICE_SIRET:
        return sum(int(d) for d in siret) % 5 == 0

    return luhn_checksum_valid(siret)


def compute_french_tva(siren: str) -> str:
    """Compute French TVA intracommunautaire offline from a valid 9-digit SIREN."""
    if not validate_siren(siren):
        raise ValueError("Le numéro SIREN est invalide pour le calcul de la TVA.")
    key = (12 + 3 * (int(siren) % 97)) % 97
    return f"FR{key:02d}{siren}"


def validate_french_tva(tva: str | None) -> bool:
    """Validate a French TVA intracommunautaire number (format, no O/I, Luhn SIREN, key)."""
    if tva is None:
        return False

    cleaned = _WHITESPACE_HYPHEN_RE.sub("", tva.strip()).upper()
    if not FRENCH_TVA_RE.match(cleaned):
        return False

    key_part = cleaned[2:4]
    siren_part = cleaned[4:]
    if not validate_siren(siren_part):
        return False

    if key_part.isdigit():
        expected_key = (12 + 3 * (int(siren_part) % 97)) % 97
        return int(key_part) == expected_key

    return True


def validate_row(
    siren: str | None = None,
    siret: str | None = None,
    tva: str | None = None,
) -> RowValidationResult:
    """Run local deterministic sanitization, checksums, and offline TVA computation for one row."""
    result = RowValidationResult()

    sanitized_siret = sanitize_siret(siret)
    sanitized_siren = sanitize_siren(siren)

    # Handle approximate scientific-notation SIRET -> route to fuzzy matching, never direct lookup
    if sanitized_siret.is_approximate:
        result.siret = sanitized_siret.normalized
        result.route_to_fuzzy = True
        result.surviving_prefix = sanitized_siret.surviving_prefix
        result.flags.append("APPROXIMATE_SIRET")
    elif sanitized_siret.normalized is not None:
        result.siret = sanitized_siret.normalized
        if validate_siret(sanitized_siret.normalized):
            result.siret_valid = True
        else:
            result.flags.append("INVALID_SIRET")

    # Resolve SIREN: explicit SIREN takes precedence, else derive from valid non-approximate SIRET
    if sanitized_siren.is_approximate:
        result.route_to_fuzzy = True
        if result.surviving_prefix is None:
            result.surviving_prefix = sanitized_siren.surviving_prefix
        if "APPROXIMATE_SIRET" not in result.flags:
            result.flags.append("APPROXIMATE_SIRET")
    elif sanitized_siren.normalized is not None:
        result.siren = sanitized_siren.normalized
        if validate_siren(sanitized_siren.normalized):
            result.siren_valid = True
        else:
            result.flags.append("INVALID_SIREN")
    elif result.siret_valid and result.siret is not None:
        derived_siren = result.siret[:9]
        result.siren = derived_siren
        result.siren_valid = validate_siren(derived_siren)

    # Cross-check explicit SIREN vs. SIRET prefix when both are non-approximate
    if (
        sanitized_siren.normalized is not None
        and sanitized_siret.normalized is not None
        and not sanitized_siren.is_approximate
        and not sanitized_siret.is_approximate
        and result.siren is not None
        and result.siret is not None
        and len(result.siren) == 9
        and result.siren.isdigit()
        and len(result.siret) == 14
        and result.siret.isdigit()
        and result.siret[:9] != result.siren
    ):
        result.flags.append("SIREN_SIRET_MISMATCH")

    has_siren_siret_mismatch = "SIREN_SIRET_MISMATCH" in result.flags

    # TVA validation or offline computation
    if tva is not None and tva.strip():
        cleaned_tva = _WHITESPACE_HYPHEN_RE.sub("", tva.strip()).upper()
        result.tva_intra = cleaned_tva
        result.tva_source = "USER"
        is_syntax_valid = validate_french_tva(cleaned_tva)
        if not is_syntax_valid:
            result.tva_valid = False
            result.tva_status = "INVALID"
            result.flags.append("INVALID_TVA")
        elif (
            not has_siren_siret_mismatch
            and result.siren_valid
            and result.siren is not None
            and cleaned_tva[4:] != result.siren
        ):
            result.tva_valid = False
            result.tva_status = "SIREN_MISMATCH"
            result.flags.append("TVA_SIREN_MISMATCH")
        else:
            result.tva_valid = True
            result.tva_status = "USER_VALID"
    elif not has_siren_siret_mismatch and result.siren_valid and result.siren is not None:
        result.tva_intra = compute_french_tva(result.siren)
        result.tva_valid = None
        result.tva_computed = True
        result.tva_source = "CALCULATED"
        result.tva_status = "CALCULATED_THEORETICAL"

    return result
