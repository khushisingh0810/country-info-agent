import json
import logging
from typing import Any

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import GROQ_API_KEY, GROQ_MODEL, SUPPORTED_FIELDS
from app.state import AgentState

logger = logging.getLogger(__name__)

SYNTHESIS_SYSTEM_PROMPT = """\
You are a helpful assistant that answers questions about countries.

## Rules
- Answer the user's question using ONLY the data provided below.
- Do NOT add any facts, statistics, or claims that are not present in the provided data.
- If some requested data is marked as "not available", say so clearly.
- Be concise and conversational. Use natural language, not bullet points, unless
  the user is asking about multiple fields or countries.
- For comparisons, present the data side-by-side and highlight differences.
- Format large numbers in a readable way (e.g. 83,240,525 or 1.38 billion).
"""

FIELD_EXTRACTORS: dict[str, Any] = {
    "population": lambda d: f'{d.get("population", "N/A"):,}' if isinstance(d.get("population"), (int, float)) else "not available",
    "capital": lambda d: ", ".join(d.get("capital", [])) or "not available",
    "currency": lambda d: _extract_currencies(d),
    "languages": lambda d: ", ".join(d.get("languages", {}).values()) or "not available",
    "region": lambda d: d.get("region", "not available"),
    "subregion": lambda d: d.get("subregion", "not available"),
    "area": lambda d: f'{d.get("area", "N/A"):,} km²' if isinstance(d.get("area"), (int, float)) else "not available",
    "timezones": lambda d: ", ".join(d.get("timezones", [])) or "not available",
    "flag": lambda d: d.get("flag", "not available"),
    "borders": lambda d: ", ".join(d.get("borders", [])) or "none / island nation",
}


def _extract_currencies(data: dict) -> str:
    currencies = data.get("currencies")
    if not currencies or not isinstance(currencies, dict):
        return "not available"
    parts = []
    for code, info in currencies.items():
        name = info.get("name", code)
        symbol = info.get("symbol", "")
        parts.append(f"{name} ({symbol})" if symbol else name)
    return ", ".join(parts)


def synthesize_answer(state: AgentState) -> dict:
    """Build a grounded data block then ask the LLM to formulate a natural answer."""
    api_results = state.get("api_results", {})
    api_errors = state.get("api_errors", [])
    requested_fields = state.get("requested_fields", SUPPORTED_FIELDS)

    if not api_results and api_errors:
        error_summary = " ".join(api_errors)
        return {"answer": f"I wasn't able to retrieve country data. {error_summary}"}

    if not api_results:
        return {"answer": "I couldn't find any data for the countries mentioned."}

    data_block = _build_data_block(api_results, requested_fields)

    error_note = ""
    if api_errors:
        error_note = "\n\nNote — some lookups failed:\n" + "\n".join(f"- {e}" for e in api_errors)

    llm = ChatGroq(
        api_key=GROQ_API_KEY,
        model_name=GROQ_MODEL,
        temperature=0.3,
        max_tokens=512,
    )

    messages = [
        SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
        HumanMessage(content=(
            f"User question: {state['user_query']}\n\n"
            f"Country data:\n{data_block}"
            f"{error_note}"
        )),
    ]

    try:
        response = llm.invoke(messages)
        return {"answer": response.content.strip()}
    except Exception:
        logger.exception("Synthesis LLM call failed")
        return {"answer": f"Here's what I found:\n\n{data_block}{error_note}"}


def _build_data_block(api_results: dict[str, dict], fields: list[str]) -> str:
    """Programmatically extract requested fields into a readable text block."""
    sections = []
    for country_name, data in api_results.items():
        official_name = data.get("name", {}).get("common", country_name)
        lines = [f"## {official_name}"]
        for field in fields:
            extractor = FIELD_EXTRACTORS.get(field)
            if extractor:
                try:
                    value = extractor(data)
                except Exception:
                    value = "not available"
                lines.append(f"- {field}: {value}")
        sections.append("\n".join(lines))
    return "\n\n".join(sections)
