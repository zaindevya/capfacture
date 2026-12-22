"""Offline unit tests for CSV/Excel ingestion & French header mapping (SWE-CLN-001)."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from app.modules.cleaner.sniffer import (
    MAX_FILE_SIZE_BYTES,
    FileTooLargeError,
    IngestionError,
    TooManyRowsError,
    UnsupportedFileFormatError,
    detect_delimiter,
    detect_encoding,
    ingest_file,
    map_columns,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.swe("SWE-CLN-001")
def test_ingest_cp1252_semicolon_csv() -> None:
    """CP1252 semicolon CSV with French accents decodes cleanly without replacement chars."""
    raw = (FIXTURES_DIR / "clients_cp1252_semicolon.csv").read_bytes()
    result = ingest_file(raw, "clients_cp1252_semicolon.csv")

    assert result.file_format == "csv"
    assert result.encoding in {"cp1252", "iso-8859-1"}
    assert result.delimiter == ";"
    assert result.row_count == 6
    names = result.dataframe["Raison Sociale"].to_list()
    assert "Boulangerie Étoile" in names
    assert "Café de la Gare" in names
    assert all("\ufffd" not in n for n in names if n is not None)


@pytest.mark.swe("SWE-CLN-001")
def test_ingest_utf8_bom_comma_csv_and_alternate_headers() -> None:
    """UTF-8-BOM comma CSV decodes cleanly and maps alternate French ERP headers."""
    raw = (FIXTURES_DIR / "clients_utf8_bom_comma.csv").read_bytes()
    result = ingest_file(raw, "clients_utf8_bom_comma.csv")

    assert result.encoding == "utf-8-sig"
    assert result.delimiter == ","
    assert result.row_count == 6
    assert result.column_mapping.raison_sociale == "Dénomination Sociale"
    assert result.column_mapping.siren == "N° SIREN"
    assert result.column_mapping.siret == "N° SIRET"
    assert result.column_mapping.tva == "TVA Intracommunautaire"
    assert result.column_mapping.adresse == "Adresse Postale"
    assert result.column_mapping.code_postal == "CP"


@pytest.mark.swe("SWE-CLN-001")
def test_ingest_tab_and_pipe_delimiters() -> None:
    """Tab and pipe delimiters are sniffed accurately."""
    tab_raw = (FIXTURES_DIR / "clients_tab.csv").read_bytes()
    tab_res = ingest_file(tab_raw, "clients_tab.csv")
    assert tab_res.delimiter == "\t"
    assert tab_res.row_count == 6

    pipe_csv = b"SIREN|Raison Sociale|Code Postal\n732829320|Acme SAS|75001\n"
    pipe_res = ingest_file(pipe_csv, "clients_pipe.csv")
    assert pipe_res.delimiter == "|"
    assert pipe_res.row_count == 1


@pytest.mark.swe("SWE-CLN-001")
def test_ingest_dirty_xlsx_preserves_strings() -> None:
    """XLSX ingestion via fastexcel preserves leading zeros and scientific notation as strings."""
    raw = (FIXTURES_DIR / "clients_dirty.xlsx").read_bytes()
    result = ingest_file(raw, "clients_dirty.xlsx")

    assert result.file_format == "xlsx"
    assert result.row_count == 6
    assert result.column_mapping.siren == "SIREN"
    assert result.column_mapping.siret == "SIRET"
    sirens = result.dataframe["SIREN"].to_list()
    assert "55203251" in sirens
    sirets = result.dataframe["SIRET"].to_list()
    assert "7,32829E+13" in sirets


@pytest.mark.swe("SWE-CLN-001")
def test_reject_oversized_and_unsupported_files() -> None:
    """Files > 25 MB or unsupported extensions raise French errors with HTTP 400."""
    oversized = b"a" * (MAX_FILE_SIZE_BYTES + 1)
    with pytest.raises(FileTooLargeError) as exc_size:
        ingest_file(oversized, "huge.csv")
    assert exc_size.value.http_status == 400
    assert "25 Mo" in exc_size.value.message

    with pytest.raises(UnsupportedFileFormatError) as exc_fmt:
        ingest_file(b"%PDF-1.4", "facture.pdf")
    assert exc_fmt.value.http_status == 400
    assert ".csv, .xlsx et .xls" in exc_fmt.value.message

    with pytest.raises(IngestionError) as exc_empty:
        ingest_file(b"", "empty.csv")
    assert exc_empty.value.http_status == 400


@pytest.mark.swe("SWE-CLN-001")
def test_ingest_10k_rows_within_3s() -> None:
    """10,000-row CSV ingestion completes well within the 3 s SLA."""
    header = "SIREN;Raison Sociale;Code Postal\n"
    row = "732829320;Boulangerie Étoile;75002\n"
    payload = (header + row * 10_000).encode("utf-8")

    start = time.perf_counter()
    result = ingest_file(payload, "perf_10k.csv")
    elapsed = time.perf_counter() - start

    assert result.row_count == 10_000
    assert elapsed <= 3.0


@pytest.mark.swe("SWE-CLN-001")
def test_detect_encoding_and_delimiter_helpers() -> None:
    """Direct helper checks for UTF-8, UTF-8-BOM, and delimiter fallback."""
    assert detect_encoding(b"\xef\xbb\xbfSIREN;Nom\n") == "utf-8-sig"
    assert detect_encoding(b"SIREN;Nom\n") == "utf-8"
    assert detect_delimiter("SIREN;Nom\n732829320;Test\n") == ";"
    mapping = map_columns(["Numéro SIRET", "Entreprise", "CP"])
    assert mapping.siret == "Numéro SIRET"
    assert mapping.raison_sociale == "Entreprise"
    assert mapping.code_postal == "CP"


@pytest.mark.swe("SWE-CLN-001")
def test_reject_csv_and_xlsx_exceeding_max_rows() -> None:
    """CSV and XLSX inputs exceeding max_rows raise TooManyRowsError (HTTP 413, French)."""
    csv_raw = b"SIREN;Raison Sociale\n732829320;A\n732829320;B\n732829320;C\n"
    with pytest.raises(TooManyRowsError) as exc_csv:
        ingest_file(csv_raw, "too_many.csv", max_rows=2)
    assert exc_csv.value.http_status == 413
    assert "2 lignes" in exc_csv.value.message

    xlsx_raw = (FIXTURES_DIR / "clients_dirty.xlsx").read_bytes()
    with pytest.raises(TooManyRowsError) as exc_xlsx:
        ingest_file(xlsx_raw, "clients_dirty.xlsx", max_rows=3)
    assert exc_xlsx.value.http_status == 413
    assert "3 lignes" in exc_xlsx.value.message
