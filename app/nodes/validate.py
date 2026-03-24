import re
import logging

from app.config import MAX_INPUT_LENGTH
from app.state import AgentState

logger = logging.getLogger(__name__)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


def validate_input(state: AgentState) -> dict:
    """Sanitize and validate the raw user query.

    Sets is_in_scope=False with a helpful answer when input is invalid,
    so downstream nodes can short-circuit.
    """
    query = state.get("user_query", "")

    if not isinstance(query, str):
        logger.warning("Non-string query received: %s", type(query))
        return _reject("Please provide your question as text.")

    cleaned = _CONTROL_CHAR_RE.sub("", query)
    cleaned = " ".join(cleaned.split())

    if not cleaned:
        return _reject("It looks like your message was empty. Please ask a question about a country.")

    if len(cleaned) > MAX_INPUT_LENGTH:
        return _reject(
            f"Your question is too long ({len(cleaned)} characters). "
            f"Please keep it under {MAX_INPUT_LENGTH} characters."
        )

    return {"user_query": cleaned}


def _reject(message: str) -> dict:
    return {
        "is_in_scope": False,
        "answer": message,
        "countries": [],
        "requested_fields": [],
    }
