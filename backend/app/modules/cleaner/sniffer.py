"""CSV/Excel ingestion, encoding/delimiter sniffing, and French header mapping (SWE-CLN-001)."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import fastexcel
import polars as pl
from charset_normalizer import from_bytes

from app.config import settings

MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024
SUPPORTED_EXTENSIONS = frozenset({".csv", ".xlsx", ".xls"})
CANDIDATE_DELIMITERS: tuple[str, ...] = (";", ",", "\t", "|")

_TRAILING_DOT_ZERO_RE = re.compile(r"^(\d+)\.0+$")


class IngestionError(Exception):
    """Base exception raised during file ingestion, always carrying a French message."""

    def __init__(self, message: str, http_status: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.http_status = http_status


class FileTooLargeError(IngestionError):
    """Raised when an uploaded file exceeds 25 MB."""

    def __init__(self) -> None:
        super().__init__(
            "Le fichier dépasse la taille maximale autorisée de 25 Mo.",
            http_status=400,
        )


class TooManyRowsError(IngestionError):
    """Raised when an uploaded CSV/Excel file exceeds the maximum allowed row count."""

    def __init__(self, max_rows: int) -> None:
        formatted = f"{max_rows:,}".replace(",", " ")
        super().__init__(
            f"Le fichier dépasse la limite autorisée de {formatted} lignes.",
            http_status=413,
        )


class UnsupportedFileFormatError(IngestionError):
    """Raised when an uploaded file extension is not .csv, .xlsx, or .xls."""

    def __init__(self) -> None:
        super().__init__(
            "Format de fichier non pris en charge. "
            "Seuls les fichiers .csv, .xlsx et .xls sont acceptés.",
            http_status=400,
        )


@dataclass(frozen=True, slots=True)
class ColumnMapping:
    """Mapped source column names for French B2B identification fields."""

    siren: str | None = None
    siret: str | None = None
    tva: str | None = None
    raison_sociale: str | None = None
    adresse: str | None = None
    code_postal: str | None = None


@dataclass(slots=True)
class IngestionResult:
    """Result of ingesting a CSV or Excel file as all-string Polars DataFrame."""

    dataframe: pl.DataFrame
    encoding: str | None
    delimiter: str | None
    file_format: Literal["csv", "xlsx", "xls"]
    column_mapping: ColumnMapping
    row_count: int


_HEADER_SYNONYMS: dict[str, tuple[str, ...]] = {
    "siret": (
        "siret",
        "num siret",
        "numero siret",
        "n siret",
        "no siret",
        "code siret",
        "siret etablissement",
    ),
    "siren": (
        "siren",
        "num siren",
        "numero siren",
        "n siren",
        "no siren",
        "code siren",
        "siren client",
        "siren fournisseur",
    ),
    "tva": (
        "tva",
        "num tva",
        "numero tva",
        "n tva",
        "tva intra",
        "tva intracommunautaire",
        "numero tva intracommunautaire",
        "vat",
        "vat number",
    ),
    "raison_sociale": (
        "raison sociale",
        "denomination",
        "denomination sociale",
        "nom",
        "nom client",
        "nom entreprise",
        "societe",
        "entreprise",
        "client",
        "company",
        "company name",
    ),
    "adresse": (
        "adresse",
        "adresse postale",
        "adresse facturation",
        "rue",
        "voie",
        "address",
    ),
    "code_postal": (
        "code postal",
        "cp",
        "c postal",
        "postal code",
        "zip",
        "zip code",
    ),
}


def _normalize_header(header: str) -> str:
    """Normalize a column header by stripping accents, lowering case, and collapsing punctuation."""
    decomposed = unicodedata.normalize("NFKD", header)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-zA-Z0-9]+", " ", ascii_only).strip().lower()
    return re.sub(r"\s+", " ", cleaned)


def detect_encoding(data: bytes) -> str:
    """Detect text encoding among UTF-8-BOM, UTF-8, CP1252, and ISO-8859-1."""
    if data.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"

    try:
        data.decode("utf-8", errors="strict")
        return "utf-8"
    except UnicodeDecodeError:
        pass

    match = from_bytes(data).best()
    if match is not None:
        enc = match.encoding.lower()
        if enc in {"cp1252", "windows_1252", "windows-1252"}:
            return "cp1252"
        if enc in {"iso8859_1", "iso-8859-1", "latin_1", "latin-1"}:
            return "iso-8859-1"
        try:
            data.decode(match.encoding, errors="strict")
            return match.encoding
        except (LookupError, UnicodeDecodeError):
            pass

    for fallback in ("cp1252", "iso-8859-1"):
        try:
            data.decode(fallback, errors="strict")
            return fallback
        except UnicodeDecodeError:
            continue

    raise IngestionError(
        "Impossible de détecter l'encodage du fichier CSV (UTF-8 ou CP1252 attendu)."
    )


def detect_delimiter(text: str) -> str:
    """Sniff CSV delimiter from {';', ',', '\\t', '|'} over the first 20 non-empty lines."""
    lines = [line for line in text.splitlines() if line.strip()][:20]
    if not lines:
        return ";"

    sample = "\n".join(lines)
    best_delimiter = ";"
    best_score: tuple[int, int] = (-1, -1)

    for candidate in CANDIDATE_DELIMITERS:
        try:
            rows = list(csv.reader(lines, delimiter=candidate))
        except csv.Error:
            continue
        col_counts = [len(row) for row in rows if row]
        if not col_counts:
            continue
        max_cols = max(col_counts)
        if max_cols < 2:
            continue
        consistent_rows = sum(1 for c in col_counts if c == col_counts[0])
        score = (consistent_rows, max_cols)
        if score > best_score:
            best_score = score
            best_delimiter = candidate

    if best_score[0] > 0:
        return best_delimiter

    try:
        dialect = csv.Sniffer().sniff(sample, delimiters="".join(CANDIDATE_DELIMITERS))
        if dialect.delimiter in CANDIDATE_DELIMITERS:
            return dialect.delimiter
    except csv.Error:
        pass

    return ";"


def map_columns(headers: Sequence[str]) -> ColumnMapping:
    """Auto-map source headers to canonical French identification fields."""
    normalized_headers = [(raw, _normalize_header(raw)) for raw in headers]
    assigned_raw: set[str] = set()
    resolved: dict[str, str | None] = {field: None for field in _HEADER_SYNONYMS}

    # Pass 1: exact normalized match
    for field, synonyms in _HEADER_SYNONYMS.items():
        for raw, norm in normalized_headers:
            if raw in assigned_raw:
                continue
            if norm in synonyms:
                resolved[field] = raw
                assigned_raw.add(raw)
                break

    # Pass 2: substring match for remaining unmapped fields
    for field, synonyms in _HEADER_SYNONYMS.items():
        if resolved[field] is not None:
            continue
        for raw, norm in normalized_headers:
            if raw in assigned_raw or not norm:
                continue
            if any(syn in norm for syn in synonyms):
                resolved[field] = raw
                assigned_raw.add(raw)
                break

    return ColumnMapping(
        siren=resolved["siren"],
        siret=resolved["siret"],
        tva=resolved["tva"],
        raison_sociale=resolved["raison_sociale"],
        adresse=resolved["adresse"],
        code_postal=resolved["code_postal"],
    )


def _clean_excel_string_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Cast all Excel columns to String and strip '.0' float artifacts on integer-like cells."""
    exprs: list[pl.Expr] = []
    for col in df.columns:
        expr = (
            pl.col(col).cast(pl.String).str.replace(_TRAILING_DOT_ZERO_RE.pattern, "$1").alias(col)
        )
        exprs.append(expr)
    return df.with_columns(exprs)


def ingest_file(
    data: bytes,
    filename: str,
    *,
    max_rows: int | None = None,
) -> IngestionResult:
    """Ingest a .csv, .xlsx, or .xls file (<= 25 MB) into an all-string Polars DataFrame."""
    if not data:
        raise IngestionError("Le fichier fourni est vide.")

    if len(data) > MAX_FILE_SIZE_BYTES:
        raise FileTooLargeError()

    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileFormatError()

    effective_max_rows = settings.max_csv_rows if max_rows is None else max_rows

    if ext == ".csv":
        encoding = detect_encoding(data)
        text = data.decode(encoding)
        delimiter = detect_delimiter(text)
        utf8_bytes = text.encode("utf-8")
        try:
            df = pl.read_csv(
                io.BytesIO(utf8_bytes),
                separator=delimiter,
                infer_schema_length=0,
                truncate_ragged_lines=True,
            )
        except Exception as exc:
            raise IngestionError(
                "Impossible de lire le fichier CSV. Vérifiez le format des colonnes."
            ) from exc

        if df.height > effective_max_rows:
            raise TooManyRowsError(effective_max_rows)

        mapping = map_columns(df.columns)
        return IngestionResult(
            dataframe=df,
            encoding=encoding,
            delimiter=delimiter,
            file_format="csv",
            column_mapping=mapping,
            row_count=df.height,
        )

    # .xlsx / .xls via fastexcel (calamine)
    file_format: Literal["xlsx", "xls"] = "xlsx" if ext == ".xlsx" else "xls"
    try:
        reader = fastexcel.read_excel(data)
        sheet = reader.load_sheet(0, dtypes="string")
        df = _clean_excel_string_columns(sheet.to_polars())
    except Exception as exc:
        raise IngestionError(
            "Impossible de lire le fichier Excel. Vérifiez que le classeur n'est pas corrompu."
        ) from exc

    if df.height > effective_max_rows:
        raise TooManyRowsError(effective_max_rows)

    mapping = map_columns(df.columns)
    return IngestionResult(
        dataframe=df,
        encoding=None,
        delimiter=None,
        file_format=file_format,
        column_mapping=mapping,
        row_count=df.height,
    )
