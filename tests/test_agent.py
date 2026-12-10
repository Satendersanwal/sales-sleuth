import json

from langchain_core.messages import AIMessage

from app.agent import build_agent, make_tools, run_agent

from .conftest import ScriptedModel, call


def run(model, db, embedder):
    return list(run_agent(build_agent(model, make_tools(db, embedder)), "Why did sales drop?"))


def test_agent_fixes_a_bad_query_then_searches_documents(db, embedder):
    model = ScriptedModel(
        call("query_sales", pipeline='[{"$out": "x"}]'),
        call("query_sales", pipeline=json.dumps([{"$count": "orders"}])),
        call("search_documents", query="payment gateway outage"),
        AIMessage(content="Payments were down."),
    )

    events = run(model, db, embedder)

    results = [e["output"] for e in events if e["type"] == "tool_result"]
    assert "not allowed" in results[0]["error"]
    assert results[1]["rows"][0]["orders"] > 0
    assert results[2]["matches"]
    assert events[-1] == {"type": "answer", "text": "Payments were down."}
    # The error was handed back to the model, which is what lets it correct itself.
    assert "not allowed" in model.seen[1][-1].content


def test_model_is_told_when_results_are_cut_off(db, embedder):
    query_sales = make_tools(db, embedder)[0]

    everything = json.loads(query_sales.invoke({"pipeline": '[{"$match": {}}]'}))
    total = json.loads(query_sales.invoke({"pipeline": '[{"$count": "orders"}]'}))

    assert "Cut off" in everything["note"]
    assert "note" not in total


def test_agent_stops_if_the_model_never_finishes(db, embedder):
    model = ScriptedModel(*[call("search_documents", query="x") for _ in range(30)])

    events = run(model, db, embedder)

    assert events[-1]["type"] == "error"
