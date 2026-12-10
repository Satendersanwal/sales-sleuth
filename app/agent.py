"""The agent: a LangGraph loop where the model picks a tool, reads the result, and repeats."""
import json
from collections.abc import Iterator
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from . import config
from .rag import search
from .safe_query import MAX_ROWS, run_pipeline

SYSTEM_PROMPT = """You are SalesSleuth, a data analyst for an online electronics store in India.

You have two tools:
- query_sales: runs a MongoDB aggregation pipeline on the orders collection.
- search_documents: searches company documents (incident reports, campaign notes, pricing decisions, metric definitions, policies).

The orders collection covers 1 January 2026 to 30 June 2026. Each order has:
  order_id (string), date (datetime), product (string), category ("Audio", "Wearables", "Accessories"),
  region ("North", "South", "East", "West"), channel ("app", "web"), payment_method ("upi", "card", "cod"),
  quantity (int), unit_price (int, rupees), amount (int, rupees), status ("completed", "failed", "refunded").
Products: Wireless Earbuds, Smart Watch, Bluetooth Speaker, Phone Case, Power Bank, Laptop Stand.

Write dates in pipelines as {"$date": "2026-03-01T00:00:00Z"}. To group by day or month, use $dateToString.

Rules:
1. Never guess a number. Every number in your answer must come from query_sales.
2. Revenue means the sum of amount for orders with status "completed".
3. For "why" questions, first confirm the change in the data, then search the documents for the cause.
4. If a query returns an error, read it, fix the pipeline and try again.
5. If neither the data nor the documents explain something, say so. Do not invent a cause.
6. Keep the answer short: the direct answer first, then the evidence. Name any document you relied on.
7. Only answer questions about this store.
8. Results are cut off at 50 rows, so compare months or weeks before looking at single days.
9. Failed and refunded orders earn nothing: never call their amount revenue."""


def _to_json(value):
    return value.isoformat() if isinstance(value, datetime) else str(value)


def make_tools(db, embedder) -> list:
    @tool
    def query_sales(pipeline: str) -> str:
        """Run a MongoDB aggregation pipeline, given as a JSON array string, on the orders collection."""
        try:
            rows = run_pipeline(db, pipeline)
            result = {"rows": rows}
            if len(rows) == MAX_ROWS:
                result["note"] = f"Cut off at {MAX_ROWS} rows. Group more coarsely to see everything."
            return json.dumps(result, default=_to_json)
        except Exception as error:  # returned to the model so it can correct itself
            return json.dumps({"error": str(error)[:300]})

    @tool
    def search_documents(query: str) -> str:
        """Search company documents for explanations, definitions and policies."""
        return json.dumps({"matches": search(db, embedder, query)})

    return [query_sales, search_documents]


def build_agent(llm, tools: list):
    model = llm.bind_tools(tools)

    def decide(state: MessagesState):
        return {"messages": [model.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", decide)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # tool call -> tools, otherwise finish
    graph.add_edge("tools", "agent")
    return graph.compile()


def _text_of(message) -> str:
    if isinstance(message.content, str):
        return message.content
    parts = [p if isinstance(p, str) else p.get("text", "") for p in message.content]
    return "".join(parts)


def run_agent(agent, question: str) -> Iterator[dict]:
    """Yield one event per thing the agent does, so the UI can show its work live."""
    steps = {"recursion_limit": config.MAX_AGENT_STEPS * 2 + 1}
    try:
        for update in agent.stream({"messages": [HumanMessage(question)]}, steps, stream_mode="updates"):
            for node, change in update.items():
                for message in change["messages"]:
                    if node == "tools":
                        try:
                            output = json.loads(message.content)
                        except json.JSONDecodeError:
                            output = {"error": message.content}
                        yield {"type": "tool_result", "id": message.tool_call_id, "tool": message.name, "output": output}
                    elif message.tool_calls:
                        for call in message.tool_calls:
                            yield {"type": "tool_call", "id": call["id"], "tool": call["name"], "input": call["args"]}
                    else:
                        yield {"type": "answer", "text": _text_of(message) or "I couldn't produce an answer."}
    except GraphRecursionError:
        yield {"type": "error", "message": "I took too many steps without reaching an answer. Try a more specific question."}
