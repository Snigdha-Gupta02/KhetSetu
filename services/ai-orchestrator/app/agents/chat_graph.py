"""The LangGraph that runs one chat message."""

from __future__ import annotations

from collections.abc import Callable

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.balance_sheet_agent import BalanceSheetAgent
from app.agents.chatbot_agent import ChatbotAgent
from app.agents.data_entry_agent import DataEntryAgent
from app.agents.routing import BALANCE_NODE, CHATBOT_NODE, DATA_ENTRY_NODE
from app.agents.state import ChatState
from app.agents.supervisor import CLASSIFY_NODE, END_NODE, REFUSE_NODE, Supervisor

RESOLVE_NODE = "resolve"


def _end_or(next_node: str) -> Callable[[ChatState], str]:
    def route(state: ChatState) -> str:
        return END_NODE if state.is_finished else next_node

    return route


def build_chat_graph(
    supervisor: Supervisor,
    data_entry: DataEntryAgent,
    balance_sheet: BalanceSheetAgent,
    chatbot: ChatbotAgent,
) -> CompiledStateGraph:
    """Wire the supervisor and the agents into one graph."""
    graph = StateGraph(ChatState)
    graph.add_node(CLASSIFY_NODE, supervisor.classify)
    graph.add_node(REFUSE_NODE, supervisor.refuse)
    graph.add_node(DATA_ENTRY_NODE, data_entry.extract)
    graph.add_node(RESOLVE_NODE, data_entry.resolve)
    graph.add_node(BALANCE_NODE, balance_sheet.answer)
    graph.add_node(CHATBOT_NODE, chatbot.answer)
    graph.add_conditional_edges(
        START,
        supervisor.next_after_start,
        {
            CLASSIFY_NODE: CLASSIFY_NODE,
            DATA_ENTRY_NODE: DATA_ENTRY_NODE,
            BALANCE_NODE: BALANCE_NODE,
            CHATBOT_NODE: CHATBOT_NODE,
        },
    )
    graph.add_conditional_edges(
        CLASSIFY_NODE,
        supervisor.next_after_classify,
        {
            DATA_ENTRY_NODE: DATA_ENTRY_NODE,
            BALANCE_NODE: BALANCE_NODE,
            CHATBOT_NODE: CHATBOT_NODE,
            REFUSE_NODE: REFUSE_NODE,
            END_NODE: END,
        },
    )
    graph.add_conditional_edges(
        DATA_ENTRY_NODE, _end_or(RESOLVE_NODE), {RESOLVE_NODE: RESOLVE_NODE, END_NODE: END}
    )
    graph.add_edge(RESOLVE_NODE, END)
    graph.add_edge(BALANCE_NODE, END)
    graph.add_edge(CHATBOT_NODE, END)
    graph.add_edge(REFUSE_NODE, END)
    return graph.compile()
