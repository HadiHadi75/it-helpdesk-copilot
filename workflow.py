from pathlib import Path
import sys
from typing import TypedDict

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from rag import answer_from_evidence, build_index, format_evidence, retrieve

SERVER = Path(__file__).resolve().with_name("ticket_server.py")


class HelpdeskState(TypedDict, total=False):
    mode: str
    message: str
    ticket_id: str
    draft: str
    evidence: str
    answer: str
    approved: bool
    trace: list[str]


def build_workflow():
    index = build_index()

    def choose_path(state: HelpdeskState):
        return state["mode"]

    def retrieve_node(state: HelpdeskState):
        passages = retrieve(index, state["message"])
        return {
            "evidence": format_evidence(passages),
            "trace": ["Searched the policy index"],
        }

    def answer(state: HelpdeskState):
        return {
            "answer": answer_from_evidence(state["message"], state["evidence"]),
            "trace": [*state["trace"], "Generated an answer from the passages"],
        }

    def draft_ticket(state: HelpdeskState):
        return {
            "draft": state["message"],
            "trace": ["Prepared a ticket draft"],
        }

    def approval(state: HelpdeskState):
        approved = interrupt({"draft": state["draft"]}) is True
        decision = "Approved" if approved else "Rejected"
        return {
            "approved": approved,
            "trace": [*state["trace"], f"Human decision: {decision}"],
        }

    def after_approval(state: HelpdeskState):
        return "submit" if state["approved"] else "reject"

    async def submit(state: HelpdeskState):
        transport = StdioTransport(command=sys.executable, args=[str(SERVER)])
        async with Client(transport) as client:
            result = await client.call_tool(
                "create_ticket",
                {
                    "ticket_id": state["ticket_id"],
                    "description": state["draft"],
                },
            )
        return {
            "answer": f"Created ticket {result.data}.",
            "trace": [*state["trace"], "Called create_ticket through MCP"],
        }

    def reject(state: HelpdeskState):
        return {
            "answer": "Ticket rejected. No ticket was created.",
            "trace": [*state["trace"], "Ended without calling MCP"],
        }

    graph = StateGraph(HelpdeskState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("answer", answer)
    graph.add_node("draft_ticket", draft_ticket)
    graph.add_node("approval", approval)
    graph.add_node("submit", submit)
    graph.add_node("reject", reject)

    graph.add_conditional_edges(
        START, choose_path, {"policy": "retrieve", "ticket": "draft_ticket"}
    )
    graph.add_edge("retrieve", "answer")
    graph.add_edge("answer", END)
    graph.add_edge("draft_ticket", "approval")
    graph.add_conditional_edges(
        "approval", after_approval, {"submit": "submit", "reject": "reject"}
    )
    graph.add_edge("submit", END)
    graph.add_edge("reject", END)

    return graph.compile(checkpointer=InMemorySaver())