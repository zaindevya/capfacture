"""Offline unit tests for DINUM AIMD client, 30-day cache, and fuzzy matcher."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
import respx

from app.config import settings
from app.modules.cleaner.dinum_client import AIMDRateLimiter, DinumClient


class InMemorySireneCache:
    """In-memory 30-day SIRENE cache for offline unit tests."""

    def __init__(self, ttl_days: int = 30) -> None:
        self.ttl_days = ttl_days
        self.entries: dict[str, tuple[dict[str, Any], str, datetime]] = {}

    async def get(self, siren: str) -> tuple[dict[str, Any], str] | None:
        entry = self.entries.get(siren)
        if entry is None:
            return None
        payload, statut, cached_at = entry
        if cached_at <= datetime.now(UTC) - timedelta(days=self.ttl_days):
            return None
        return payload, statut

    async def upsert(self, siren: str, payload: dict[str, Any], statut_diffusion: str) -> None:
        self.entries[siren] = (payload, statut_diffusion, datetime.now(UTC))


@pytest.mark.swe("SWE-CLN-004")
async def test_aimd_429_retry_after_backoff_and_rate_floor() -> None:
    """Verify User-Agent header, AIMD +0.1 ramp, 429 Retry-After halving, and RATE_FLOOR."""
    backoff_sleeps: list[float] = []

    async def fake_backoff_sleep(seconds: float) -> None:
        backoff_sleeps.append(seconds)

    async def noop_sleep(_: float) -> None:
        return None

    limiter = AIMDRateLimiter(rate=5.0, max_rate=6.5, rate_floor=1.0, sleep_fn=noop_sleep)
    cache = InMemorySireneCache()

    with respx.mock(base_url=settings.dinum_base_url) as mock:
        route = mock.get("/search").mock(
            side_effect=[
                httpx.Response(429, headers={"Retry-After": "2"}),
                httpx.Response(429),  # fallback 2**1 = 2s
                httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "siren": "732829320",
                                "nom_complet": "ENTREPRISE TEST SAS",
                                "etat_administratif": "A",
                                "statut_diffusion": "O",
                                "siege": {
                                    "siret": "73282932000074",
                                    "adresse": "10 RUE DE LA PAIX 75002 PARIS",
                                    "code_postal": "75002",
                                    "etat_administratif": "A",
                                },
                            }
                        ]
                    },
                ),
            ]
        )

        async with httpx.AsyncClient(
            base_url=settings.dinum_base_url,
            headers={"User-Agent": settings.dinum_user_agent},
        ) as http:
            client = DinumClient(
                cache=cache, http_client=http, limiter=limiter, sleep_fn=fake_backoff_sleep
            )
            res = await client.enrich_direct(siren="732829320", siret="73282932000074")

    assert res.status == "VALID"
    assert res.raison_sociale == "ENTREPRISE TEST SAS"
    assert route.call_count == 3
    assert route.calls[0].request.headers["User-Agent"] == settings.dinum_user_agent
    assert backoff_sleeps == [2.0, 2.0]
    # 5.0 -> 2.5 -> 1.25 -> +0.1 = 1.35
    assert limiter.rate == pytest.approx(1.35)


@pytest.mark.swe("SWE-CLN-004")
async def test_aimd_exhausts_5_retries_marks_dinum_unavailable() -> None:
    """After 5 retries on 429, row is marked DINUM_UNAVAILABLE without raising."""
    backoff_sleeps: list[float] = []

    async def fake_backoff_sleep(seconds: float) -> None:
        backoff_sleeps.append(seconds)

    async def noop_sleep(_: float) -> None:
        return None

    limiter = AIMDRateLimiter(rate=2.0, rate_floor=1.0, max_retries=5, sleep_fn=noop_sleep)
    cache = InMemorySireneCache()

    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(return_value=httpx.Response(429, headers={"Retry-After": "1"}))
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(
                cache=cache, http_client=http, limiter=limiter, sleep_fn=fake_backoff_sleep
            )
            res = await client.enrich_direct(
                siren="732829320", raw_name="CLIENT ORIGINAL", raw_address="1 RUE TEST"
            )

    assert res.status == "DINUM_UNAVAILABLE"
    assert res.raison_sociale == "CLIENT ORIGINAL"
    assert limiter.rate == 1.0
    assert len(backoff_sleeps) == 5


@pytest.mark.swe("SWE-CLN-004")
async def test_sirene_cache_30_day_hit_vs_stale_miss() -> None:
    """Fresh cache entry (<30d) avoids HTTP; stale entry (>30d) triggers DINUM refresh."""
    cache = InMemorySireneCache(ttl_days=30)
    fresh_payload = {
        "siren": "732829320",
        "nom_complet": "CACHED SAS",
        "etat_administratif": "A",
        "statut_diffusion": "O",
        "siege": {"siret": "73282932000074", "adresse": "1 RUE CACHE", "etat_administratif": "A"},
    }
    cache.entries["732829320"] = (fresh_payload, "O", datetime.now(UTC) - timedelta(days=5))

    with respx.mock(base_url=settings.dinum_base_url) as mock:
        route = mock.get("/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "siren": "732829320",
                            "nom_complet": "REFRESHED SAS",
                            "etat_administratif": "A",
                            "statut_diffusion": "O",
                            "siege": {
                                "siret": "73282932000074",
                                "adresse": "2 RUE NEUVE",
                                "etat_administratif": "A",
                            },
                        }
                    ]
                },
            )
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            hit = await client.enrich_direct(siren="732829320")
            assert hit.raison_sociale == "CACHED SAS"
            assert route.call_count == 0

            # Age entry beyond 30 days -> stale miss
            cache.entries["732829320"] = (
                fresh_payload,
                "O",
                datetime.now(UTC) - timedelta(days=31),
            )
            miss = await client.enrich_direct(siren="732829320")
            assert miss.raison_sociale == "REFRESHED SAS"
            assert route.call_count == 1


@pytest.mark.swe("SWE-CLN-004")
async def test_establishment_level_closed_entity() -> None:
    """Active legal unit with closed or missing SIRET establishment flags appropriately."""
    cache = InMemorySireneCache()
    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "siren": "732829320",
                            "nom_complet": "ACTIVE UNIT SAS",
                            "etat_administratif": "A",
                            "statut_diffusion": "O",
                            "siege": {
                                "siret": "73282932000074",
                                "adresse": "SIEGE PARIS",
                                "etat_administratif": "A",
                            },
                            "matching_etablissements": [
                                {
                                    "siret": "73282932000082",
                                    "adresse": "ANCIEN ETAB LYON",
                                    "etat_administratif": "F",
                                }
                            ],
                        }
                    ]
                },
            )
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            closed_etab = await client.enrich_direct(siren="732829320", siret="73282932000082")
            missing_etab = await client.enrich_direct(
                siren="732829320",
                siret="73282932099999",
                raw_name="CLIENT SA",
                raw_address="1 RUE INCONNUE",
            )

    assert closed_etab.status == "ESTABLISHMENT_CLOSED"
    assert missing_etab.status == "ESTABLISHMENT_NOT_FOUND"
    assert missing_etab.raison_sociale == "CLIENT SA"
    assert missing_etab.adresse == "1 RUE INCONNUE"


@pytest.mark.swe("SWE-CLN-005")
async def test_fuzzy_match_with_prefix_tie_breaker_and_unresolved() -> None:
    """Fuzzy matcher scores name+CP >= 0.85, uses surviving_prefix tie-breaker, else UNRESOLVED."""
    cache = InMemorySireneCache()
    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "siren": "111111119",
                                "nom_complet": "BOULANGERIE DUPONT",
                                "etat_administratif": "A",
                                "statut_diffusion": "O",
                                "siege": {
                                    "siret": "11111111900011",
                                    "code_postal": "75011",
                                    "adresse": "10 RUE A",
                                },
                            },
                            {
                                "siren": "732829320",
                                "nom_complet": "BOULANGERIE DUPONT",
                                "etat_administratif": "A",
                                "statut_diffusion": "O",
                                "siege": {
                                    "siret": "73282932000074",
                                    "code_postal": "75011",
                                    "adresse": "20 RUE B",
                                },
                            },
                        ]
                    },
                ),
                httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "siren": "999999998",
                                "nom_complet": "COMPLETEMENT DIFFERENT SARL",
                                "etat_administratif": "A",
                                "statut_diffusion": "O",
                                "siege": {"siret": "99999999800011", "code_postal": "69001"},
                            }
                        ]
                    },
                ),
            ]
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            matched = await client.fuzzy_match(
                raw_name="SARL BOULANGERIE DUPONT",
                postal_code="75011",
                surviving_prefix="732829",
            )
            unresolved = await client.fuzzy_match(
                raw_name="ENTREPRISE INTROUVABLE",
                postal_code="75011",
            )

    assert matched.status == "FUZZY_MATCH"
    assert matched.matched_siren == "732829320"
    assert matched.confidence_score is not None and matched.confidence_score >= 0.85

    assert unresolved.status == "UNRESOLVED"
    assert unresolved.matched_siren is None


@pytest.mark.swe("SWE-CLN-006")
async def test_non_diffusible_guard_and_empty_results() -> None:
    """Preserve user name/address on statut_diffusion P/[PROTÉGÉ] and results: []."""
    cache = InMemorySireneCache()
    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(
            side_effect=[
                httpx.Response(
                    200,
                    json={
                        "results": [
                            {
                                "siren": "732829320",
                                "nom_complet": "[NON-DIFFUSIBLE]",
                                "etat_administratif": "A",
                                "statut_diffusion": "P",
                                "siege": {"adresse": "[PROTÉGÉ]"},
                            }
                        ]
                    },
                ),
                httpx.Response(200, json={"results": []}),
            ]
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            partial = await client.enrich_direct(
                siren="732829320",
                raw_name="JEAN DUPONT",
                raw_address="12 RUE PRIVEE 75001 PARIS",
            )
            empty = await client.enrich_direct(
                siren="552032534",
                raw_name="SOCIETE CONFIDENTIELLE",
                raw_address="8 AVENUE SECRET 69001 LYON",
            )

    assert partial.status == "[NON-DIFFUSIBLE]"
    assert partial.raison_sociale == "JEAN DUPONT"
    assert partial.adresse == "12 RUE PRIVEE 75001 PARIS"

    assert empty.status == "NOT_FOUND_OR_NON_DIFFUSIBLE"
    assert empty.raison_sociale == "SOCIETE CONFIDENTIELLE"
    assert empty.adresse == "8 AVENUE SECRET 69001 LYON"


@pytest.mark.swe("SWE-CLN-005")
async def test_approximate_siret_requires_matching_surviving_prefix() -> None:
    """APPROXIMATE_SIRET rejects candidates not matching surviving_prefix."""
    cache = InMemorySireneCache()
    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "siren": "111111119",
                            "nom_complet": "BOULANGERIE DUPONT",
                            "etat_administratif": "A",
                            "statut_diffusion": "O",
                            "siege": {
                                "siret": "11111111900011",
                                "code_postal": "75011",
                                "adresse": "10 RUE A",
                                "etat_administratif": "A",
                            },
                        }
                    ]
                },
            )
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            res = await client.fuzzy_match(
                raw_name="BOULANGERIE DUPONT",
                postal_code="75011",
                surviving_prefix="732829",
            )

    assert res.status == "UNRESOLVED"
    assert res.matched_siren is None


@pytest.mark.swe("SWE-CLN-005")
async def test_fuzzy_match_ambiguity_margin_returns_ambiguous_match() -> None:
    """Two distinct SIREN candidates within < 0.05 score gap return AMBIGUOUS_MATCH."""
    cache = InMemorySireneCache()
    with respx.mock(base_url=settings.dinum_base_url) as mock:
        mock.get("/search").mock(
            return_value=httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "siren": "732829320",
                            "nom_complet": "BOULANGERIE DUPONT",
                            "etat_administratif": "A",
                            "statut_diffusion": "O",
                            "siege": {
                                "siret": "73282932000074",
                                "code_postal": "75011",
                                "adresse": "10 RUE A",
                                "etat_administratif": "A",
                            },
                        },
                        {
                            "siren": "552032534",
                            "nom_complet": "BOULANGERIE DUPONT",
                            "etat_administratif": "A",
                            "statut_diffusion": "O",
                            "siege": {
                                "siret": "55203253400011",
                                "code_postal": "75011",
                                "adresse": "20 RUE B",
                                "etat_administratif": "A",
                            },
                        },
                    ]
                },
            )
        )
        async with httpx.AsyncClient(base_url=settings.dinum_base_url) as http:
            client = DinumClient(cache=cache, http_client=http)
            res = await client.fuzzy_match(
                raw_name="BOULANGERIE DUPONT",
                postal_code="75011",
                raw_address="5 RUE CLIENT",
            )

    assert res.status == "AMBIGUOUS_MATCH"
    assert res.matched_siren is None
    assert res.raison_sociale == "BOULANGERIE DUPONT"
    assert res.adresse == "5 RUE CLIENT"
