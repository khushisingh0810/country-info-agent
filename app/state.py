from typing import TypedDict


class AgentState(TypedDict):
    user_query: str
    countries: list[str]
    requested_fields: list[str]
    is_in_scope: bool
    api_results: dict[str, dict]
    api_errors: list[str]
    answer: str
