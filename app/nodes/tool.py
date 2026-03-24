import asyncio
import logging

import httpx

from app.config import API_TIMEOUT
from app.state import AgentState
from app.tools.countries_api import fetch_country

logger = logging.getLogger(__name__)


async def invoke_tool(state: AgentState) -> dict:
    """Call the REST Countries API for each country in parallel."""
    countries = state.get("countries", [])
    if not countries:
        return {
            "api_results": {},
            "api_errors": ["No countries to look up."],
        }

    async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:
        tasks = [fetch_country(name, client) for name in countries]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

    api_results: dict[str, dict] = {}
    api_errors: list[str] = []

    for country_name, outcome in zip(countries, outcomes):
        if isinstance(outcome, Exception):
            logger.exception("Unexpected error for '%s'", country_name)
            api_errors.append(f"Failed to fetch data for '{country_name}'.")
            continue

        data, error = outcome
        if error:
            api_errors.append(error)
        if data:
            api_results[country_name] = data

    return {
        "api_results": api_results,
        "api_errors": api_errors,
    }
