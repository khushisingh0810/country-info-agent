import logging

from app.config import SUPPORTED_FIELDS
from app.state import AgentState

logger = logging.getLogger(__name__)

_FIELDS_LIST = ", ".join(SUPPORTED_FIELDS)


def reject_query(state: AgentState) -> dict:
    """Produce a lenient out-of-scope response.

    If an answer was already written by validate or intent nodes, keep it.
    Otherwise generate a helpful redirect message.
    """
    if state.get("answer"):
        return {}

    countries = state.get("countries", [])
    fields = state.get("requested_fields", [])

    if countries and not fields:
        answer = (
            f"I found the country you mentioned, but I'm not sure which information you need. "
            f"I can help with: {_FIELDS_LIST}. "
            f"Try asking something like \"What is the population of {countries[0]}?\""
        )
    else:
        answer = (
            "I'm designed to answer questions about countries — things like "
            "population, capital, currency, languages, area, and more. "
            "Could you rephrase your question about a specific country? "
            "For example: \"What currency does Japan use?\""
        )

    return {"answer": answer}
