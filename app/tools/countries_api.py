import logging
from typing import Optional

import httpx

from app.config import API_BASE_URL, API_TIMEOUT, API_MAX_RETRIES

logger = logging.getLogger(__name__)


async def fetch_country(
    country_name: str,
    client: httpx.AsyncClient | None = None,
) -> tuple[Optional[dict], Optional[str]]:
    """Fetch country data from the REST Countries API.

    Returns (data_dict, None) on success or (None, error_message) on failure.
    Retries once on 5xx / timeout errors.
    """
    url = f"{API_BASE_URL}/{country_name}"
    should_close = client is None

    if client is None:
        client = httpx.AsyncClient(timeout=API_TIMEOUT)

    try:
        data, error = await _fetch_with_retries(client, url, country_name)
        return data, error
    finally:
        if should_close:
            await client.aclose()


async def _fetch_with_retries(
    client: httpx.AsyncClient,
    url: str,
    country_name: str,
) -> tuple[Optional[dict], Optional[str]]:
    last_error: Optional[str] = None

    for attempt in range(1 + API_MAX_RETRIES):
        try:
            response = await client.get(url)

            if response.status_code == 404:
                return None, f"Country '{country_name}' was not found."

            if response.status_code == 429:
                return None, "The country data service is rate-limiting requests. Please try again shortly."

            if response.status_code >= 500:
                last_error = f"Country data service returned a server error (HTTP {response.status_code})."
                logger.warning("API %s error for '%s' (attempt %d)", response.status_code, country_name, attempt + 1)
                continue

            response.raise_for_status()
            results = response.json()

            if not isinstance(results, list) or len(results) == 0:
                return None, f"No data returned for '{country_name}'."

            return _pick_best_match(results, country_name), None

        except httpx.TimeoutException:
            last_error = "The country data service timed out. Please try again later."
            logger.warning("Timeout fetching '%s' (attempt %d)", country_name, attempt + 1)
            continue

        except httpx.HTTPStatusError as exc:
            return None, f"Unexpected HTTP error ({exc.response.status_code}) when looking up '{country_name}'."

        except Exception as exc:
            logger.exception("Unexpected error fetching '%s'", country_name)
            return None, f"An unexpected error occurred while looking up '{country_name}'."

    return None, last_error


def _pick_best_match(results: list[dict], query: str) -> dict:
    """Select the most relevant country when the API returns multiple matches.

    Priority: exact common-name match > independent sovereign state > highest population.
    """
    query_lower = query.lower().strip()

    for r in results:
        common = r.get("name", {}).get("common", "")
        if common.lower() == query_lower:
            return r

    independent = [r for r in results if r.get("independent") is True]
    if len(independent) == 1:
        return independent[0]

    pool = independent if independent else results
    return max(pool, key=lambda r: r.get("population", 0))
