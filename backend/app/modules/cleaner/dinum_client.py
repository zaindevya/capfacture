"""DINUM API Recherche d'Entreprises AIMD client, 30-day cache, and fuzzy matcher."""

from __future__ import annotations

import asyncio
import re
import time
import unicodedata
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

import httpx
from rapidfuzz.distance import JaroWinkler
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import SireneCache

_LEGAL_FORMS_RE = re.compile(r"\b(SARL|SASU|SAS|SA|EURL|SCI|SNC|EIRL)\b")
_NON_ALNUM_RE = re.compile(r"[^A-Z0-9]+")
_MULTI_SPACE_RE = re.compile(r"\s+")
_NON_DIFFUSIBLE_SENTINELS = ("[NON-DIFFUSIBLE]", "[PROTÉGÉ]", "[PROTEGE]")
_CLOSED_STATES = frozenset({"F", "C"})
_AMBIGUITY_MARGIN = 0.05


class DinumUnavailableError(Exception):
    """Raised when DINUM API exhausts retries."""


@dataclass(frozen=True, slots=True)
class DinumEnrichmentResult:
    """Normalized outcome of enriching a single row via DINUM or cache."""

    status: str
    matched_siren: str | None
    raison_sociale: str | None = None
    adresse: str | None = None
    code_postal: str | None = None
    etat_administratif: str | None = None
    statut_diffusion: str | None = None
    confidence_score: float | None = None


class SireneCacheStore(Protocol):
    """Protocol for 30-day SIRENE cache backends."""

    async def get(self, siren: str) -> tuple[dict[str, Any], str] | None: ...

    async def upsert(self, siren: str, payload: dict[str, Any], statut_diffusion: str) -> None: ...


class PostgresSireneCacheStore:
    """PostgreSQL-backed 30-day read-through cache for public SIRENE payloads."""

    def __init__(self, session: AsyncSession, ttl_days: int = 30) -> None:
        self._session = session
        self._ttl_days = ttl_days

    async def get(self, siren: str) -> tuple[dict[str, Any], str] | None:
        """Return (payload, statut_diffusion) if cached within ttl_days, else None."""
        cutoff = datetime.now(UTC) - timedelta(days=self._ttl_days)
        stmt = select(SireneCache).where(
            SireneCache.siren == siren,
            SireneCache.cached_at > cutoff,
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return row.payload, row.statut_diffusion.strip()

    async def upsert(self, siren: str, payload: dict[str, Any], statut_diffusion: str) -> None:
        """Insert or refresh a SIRENE cache entry."""
        now = datetime.now(UTC)
        stmt = (
            pg_insert(SireneCache)
            .values(
                siren=siren,
                payload=payload,
                statut_diffusion=statut_diffusion[:1],
                cached_at=now,
            )
            .on_conflict_do_update(
                index_elements=[SireneCache.siren],
                set_={
                    "payload": payload,
                    "statut_diffusion": statut_diffusion[:1],
                    "cached_at": now,
                },
            )
        )
        await self._session.execute(stmt)


class AIMDRateLimiter:
    """Adaptive AIMD token-bucket rate limiter for DINUM (5.0 -> 6.5 req/s, floor 1.0)."""

    def __init__(
        self,
        *,
        rate: float = 5.0,
        max_rate: float = 6.5,
        additive_step: float = 0.1,
        rate_floor: float = 1.0,
        max_retries: int = 5,
        max_backoff_seconds: float = 30.0,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self.rate = rate
        self.max_rate = max_rate
        self.additive_step = additive_step
        self.rate_floor = rate_floor
        self.max_retries = max_retries
        self.max_backoff_seconds = max_backoff_seconds
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._lock = asyncio.Lock()
        self._next_allowed = 0.0

    async def acquire(self) -> None:
        """Wait until the next request slot is permitted."""
        async with self._lock:
            now = self._clock()
            if self._next_allowed > now:
                await self._sleep(self._next_allowed - now)
                now = self._clock()
            self._next_allowed = now + (1.0 / self.rate)

    def on_success(self) -> None:
        """Additive increase on HTTP 200."""
        self.rate = min(self.max_rate, round(self.rate + self.additive_step, 4))

    def on_rate_limited(self, retry_after: str | None, attempt: int) -> float:
        """Multiplicative decrease on HTTP 429 and return backoff delay in seconds."""
        self.rate = max(self.rate_floor, self.rate * 0.5)
        if retry_after is not None:
            try:
                parsed = float(retry_after.strip())
                if parsed >= 0:
                    return parsed
            except ValueError:
                pass
        return min(float(2**attempt), self.max_backoff_seconds)


def normalize_company_name(name: str | None) -> str:
    """Normalize a French company name for Jaro-Winkler fuzzy matching."""
    if not name:
        return ""
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    upper = _NON_ALNUM_RE.sub(" ", ascii_only.upper()).strip()
    without_forms = _LEGAL_FORMS_RE.sub(" ", upper)
    collapsed = _MULTI_SPACE_RE.sub(" ", without_forms).strip()
    return collapsed or _MULTI_SPACE_RE.sub(" ", upper).strip()


def _contains_sentinel(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    upper = value.upper()
    return any(s in upper for s in _NON_DIFFUSIBLE_SENTINELS)


def _is_non_diffusible(company: dict[str, Any]) -> bool:
    """Return True when DINUM marks the company or any key field as non-diffusible/protected."""
    if str(company.get("statut_diffusion") or "").upper() in {"N", "P"}:
        return True
    for field in ("nom_complet", "nom_raison_sociale"):
        if _contains_sentinel(company.get(field)):
            return True
    siege = company.get("siege") or {}
    if isinstance(siege, dict) and _contains_sentinel(siege.get("adresse")):
        return True
    for etab in company.get("matching_etablissements") or []:
        if isinstance(etab, dict) and _contains_sentinel(etab.get("adresse")):
            return True
    return False


def _find_establishment(company: dict[str, Any], siret: str | None) -> dict[str, Any] | None:
    """Locate the matching establishment dict for a 14-digit SIRET."""
    if not siret:
        return None
    siege = company.get("siege")
    if isinstance(siege, dict) and siege.get("siret") == siret:
        return siege
    for etab in company.get("matching_etablissements") or []:
        if isinstance(etab, dict) and etab.get("siret") == siret:
            return etab
    return None


def _candidate_matches_prefix(company: dict[str, Any], prefix: str | None) -> bool:
    """Return True if candidate SIREN or any establishment SIRET starts with prefix."""
    if not prefix:
        return False
    siren = str(company.get("siren") or "")
    if siren.startswith(prefix):
        return True
    siege = company.get("siege") or {}
    if isinstance(siege, dict) and str(siege.get("siret") or "").startswith(prefix):
        return True
    for etab in company.get("matching_etablissements") or []:
        if isinstance(etab, dict) and str(etab.get("siret") or "").startswith(prefix):
            return True
    return False


class DinumClient:
    """Async DINUM API client with AIMD rate limiting, 30-day cache, and fuzzy matcher."""

    def __init__(
        self,
        *,
        cache: SireneCacheStore,
        http_client: httpx.AsyncClient | None = None,
        limiter: AIMDRateLimiter | None = None,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._cache = cache
        self._owns_client = http_client is None
        self._http = http_client or httpx.AsyncClient(
            base_url=settings.dinum_base_url,
            headers={"User-Agent": settings.dinum_user_agent},
            timeout=15.0,
        )
        self._limiter = limiter or AIMDRateLimiter(sleep_fn=sleep_fn)
        self._sleep = sleep_fn

    async def aclose(self) -> None:
        """Close owned httpx client."""
        if self._owns_client:
            await self._http.aclose()

    async def _request_json(self, params: dict[str, str]) -> dict[str, Any]:
        """Execute GET /search with AIMD pacing and up to 5 retries on 429/5xx."""
        for attempt in range(self._limiter.max_retries + 1):
            await self._limiter.acquire()
            try:
                response = await self._http.get("/search", params=params)
            except httpx.HTTPError as exc:
                if attempt >= self._limiter.max_retries:
                    raise DinumUnavailableError() from exc
                delay = self._limiter.on_rate_limited(None, attempt)
                await self._sleep(delay)
                continue

            if response.status_code == 200:
                self._limiter.on_success()
                return response.json()

            if response.status_code == 429 or response.status_code >= 500:
                if attempt >= self._limiter.max_retries:
                    raise DinumUnavailableError()
                delay = self._limiter.on_rate_limited(response.headers.get("Retry-After"), attempt)
                await self._sleep(delay)
                continue

            raise DinumUnavailableError()

        raise DinumUnavailableError()

    def _build_company_result(
        self,
        company: dict[str, Any],
        *,
        siren: str,
        siret: str | None,
        raw_name: str | None,
        raw_address: str | None,
        default_status: str = "VALID",
        confidence_score: float | None = None,
    ) -> DinumEnrichmentResult:
        if _is_non_diffusible(company):
            return DinumEnrichmentResult(
                status="[NON-DIFFUSIBLE]",
                matched_siren=siren,
                raison_sociale=raw_name,
                adresse=raw_address,
                statut_diffusion=str(company.get("statut_diffusion") or "P"),
                confidence_score=confidence_score,
            )

        legal_state = str(company.get("etat_administratif") or "").upper()
        if legal_state in _CLOSED_STATES:
            return DinumEnrichmentResult(
                status="CLOSED_ENTITY",
                matched_siren=siren,
                raison_sociale=company.get("nom_complet") or company.get("nom_raison_sociale"),
                etat_administratif=legal_state,
                statut_diffusion=str(company.get("statut_diffusion") or "O"),
                confidence_score=confidence_score,
            )

        if siret is not None:
            etab = _find_establishment(company, siret)
            if etab is None:
                return DinumEnrichmentResult(
                    status="ESTABLISHMENT_NOT_FOUND",
                    matched_siren=siren,
                    raison_sociale=raw_name,
                    adresse=raw_address,
                    etat_administratif=None,
                    statut_diffusion=str(company.get("statut_diffusion") or "O"),
                    confidence_score=confidence_score,
                )
            etab_state = str(etab.get("etat_administratif") or "").upper()
            if etab_state in _CLOSED_STATES:
                return DinumEnrichmentResult(
                    status="ESTABLISHMENT_CLOSED",
                    matched_siren=siren,
                    raison_sociale=company.get("nom_complet") or company.get("nom_raison_sociale"),
                    adresse=etab.get("adresse") or raw_address,
                    code_postal=etab.get("code_postal"),
                    etat_administratif=etab_state,
                    statut_diffusion=str(company.get("statut_diffusion") or "O"),
                    confidence_score=confidence_score,
                )
            if etab_state != "A":
                return DinumEnrichmentResult(
                    status="ESTABLISHMENT_NOT_FOUND",
                    matched_siren=siren,
                    raison_sociale=raw_name,
                    adresse=raw_address,
                    etat_administratif=etab_state or None,
                    statut_diffusion=str(company.get("statut_diffusion") or "O"),
                    confidence_score=confidence_score,
                )
        else:
            etab = company.get("siege") or {}

        return DinumEnrichmentResult(
            status=default_status,
            matched_siren=siren,
            raison_sociale=company.get("nom_complet") or company.get("nom_raison_sociale"),
            adresse=etab.get("adresse") if isinstance(etab, dict) else raw_address,
            code_postal=etab.get("code_postal") if isinstance(etab, dict) else None,
            etat_administratif=str(company.get("etat_administratif") or "A"),
            statut_diffusion=str(company.get("statut_diffusion") or "O"),
            confidence_score=confidence_score,
        )

    async def enrich_direct(
        self,
        *,
        siren: str,
        siret: str | None = None,
        raw_name: str | None = None,
        raw_address: str | None = None,
    ) -> DinumEnrichmentResult:
        """Enrich a Luhn-valid SIREN/SIRET using 30-day cache then DINUM /search."""
        cached = await self._cache.get(siren)
        if cached is not None:
            payload, _ = cached
            if siret is None or _find_establishment(payload, siret) is not None:
                return self._build_company_result(
                    payload,
                    siren=siren,
                    siret=siret,
                    raw_name=raw_name,
                    raw_address=raw_address,
                )

        query = siret or siren
        try:
            data = await self._request_json({"q": query})
        except DinumUnavailableError:
            return DinumEnrichmentResult(
                status="DINUM_UNAVAILABLE",
                matched_siren=siren,
                raison_sociale=raw_name,
                adresse=raw_address,
            )

        results = data.get("results") or []
        company = next((item for item in results if item.get("siren") == siren), None)
        if company is None:
            return DinumEnrichmentResult(
                status="NOT_FOUND_OR_NON_DIFFUSIBLE",
                matched_siren=siren,
                raison_sociale=raw_name,
                adresse=raw_address,
            )

        statut_diff = str(company.get("statut_diffusion") or "O")[:1]
        await self._cache.upsert(siren, company, statut_diff)
        return self._build_company_result(
            company,
            siren=siren,
            siret=siret,
            raw_name=raw_name,
            raw_address=raw_address,
        )

    async def fuzzy_match(
        self,
        *,
        raw_name: str | None,
        postal_code: str | None = None,
        surviving_prefix: str | None = None,
        raw_address: str | None = None,
    ) -> DinumEnrichmentResult:
        """Fuzzy-match a row by normalized name + postal code (never by APPROXIMATE_SIRET)."""
        norm_user = normalize_company_name(raw_name)
        if not norm_user:
            return DinumEnrichmentResult(
                status="UNRESOLVED",
                matched_siren=None,
                raison_sociale=raw_name,
                adresse=raw_address,
            )

        params: dict[str, str] = {"q": (raw_name or "").strip(), "per_page": "10"}
        clean_cp = (postal_code or "").strip()
        if len(clean_cp) == 5 and clean_cp.isdigit():
            params["code_postal"] = clean_cp

        try:
            data = await self._request_json(params)
        except DinumUnavailableError:
            return DinumEnrichmentResult(
                status="DINUM_UNAVAILABLE",
                matched_siren=None,
                raison_sociale=raw_name,
                adresse=raw_address,
            )

        best_by_siren: dict[str, tuple[float, dict[str, Any]]] = {}
        for item in data.get("results") or []:
            if surviving_prefix and not _candidate_matches_prefix(item, surviving_prefix):
                continue
            cand_name = normalize_company_name(
                item.get("nom_complet") or item.get("nom_raison_sociale")
            )
            if not cand_name:
                continue
            name_sim = JaroWinkler.similarity(norm_user, cand_name)
            cand_cp = str((item.get("siege") or {}).get("code_postal") or "").strip()
            cp_match = 1.0 if (clean_cp and cand_cp and clean_cp == cand_cp) else 0.0
            score = 0.7 * name_sim + 0.3 * cp_match
            if score >= 0.85:
                cand_siren = str(item.get("siren") or "")
                existing = best_by_siren.get(cand_siren)
                if existing is None or score > existing[0]:
                    best_by_siren[cand_siren] = (score, item)

        if not best_by_siren:
            return DinumEnrichmentResult(
                status="UNRESOLVED",
                matched_siren=None,
                raison_sociale=raw_name,
                adresse=raw_address,
            )

        ranked = sorted(best_by_siren.values(), key=lambda entry: entry[0], reverse=True)
        if len(ranked) >= 2 and round(ranked[0][0] - ranked[1][0], 9) < _AMBIGUITY_MARGIN:
            return DinumEnrichmentResult(
                status="AMBIGUOUS_MATCH",
                matched_siren=None,
                raison_sociale=raw_name,
                adresse=raw_address,
                confidence_score=round(ranked[0][0], 4),
            )

        best_score, best_company = ranked[0]
        cand_siren = str(best_company.get("siren") or "")
        statut_diff = str(best_company.get("statut_diffusion") or "O")[:1]
        if len(cand_siren) == 9:
            await self._cache.upsert(cand_siren, best_company, statut_diff)

        return self._build_company_result(
            best_company,
            siren=cand_siren,
            siret=None,
            raw_name=raw_name,
            raw_address=raw_address,
            default_status="FUZZY_MATCH",
            confidence_score=round(best_score, 4),
        )
