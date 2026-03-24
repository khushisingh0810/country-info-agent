"""LangGraph StateGraph assembly with conditional routing."""

from langgraph.graph import StateGraph, START, END

from app.state import AgentState
from app.nodes.validate import validate_input
from app.nodes.intent import identify_intent
from app.nodes.tool import invoke_tool
from app.nodes.synthesize import synthesize_answer
from app.nodes.reject import reject_query


def _route_after_intent(state: AgentState) -> str:
    """Conditional edge: skip API call if the query is out of scope."""
    if state.get("is_in_scope"):
        return "invoke_tool"
    return "reject_query"


def build_graph():
    """Construct and compile the country-info agent graph.

    Flow:
      START -> validate_input -> identify_intent --(in_scope?)--> invoke_tool -> synthesize_answer -> END
                                                  \--(not in scope)--> reject_query -> END
    """
    graph = StateGraph(AgentState)

    graph.add_node("validate_input", validate_input)
    graph.add_node("identify_intent", identify_intent)
    graph.add_node("invoke_tool", invoke_tool)
    graph.add_node("synthesize_answer", synthesize_answer)
    graph.add_node("reject_query", reject_query)

    graph.add_edge(START, "validate_input")
    graph.add_edge("validate_input", "identify_intent")

    graph.add_conditional_edges(
        "identify_intent",
        _route_after_intent,
        {
            "invoke_tool": "invoke_tool",
            "reject_query": "reject_query",
        },
    )

    graph.add_edge("invoke_tool", "synthesize_answer")
    graph.add_edge("synthesize_answer", END)
    graph.add_edge("reject_query", END)

    return graph.compile()


agent = build_graph()
