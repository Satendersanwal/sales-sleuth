import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app import main
from app.agent import build_agent, make_tools

from .conftest import ScriptedModel


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("MONGODB_URI", "mongodb://unused")
    monkeypatch.setenv("GOOGLE_API_KEY", "unused")
    main._recent_requests.clear()
    return TestClient(main.app)


def events_from(response):
    return [json.loads(line[5:]) for line in response.text.splitlines() if line.startswith("data:")]


def test_streams_the_answer(client, db, embedder, monkeypatch):
    agent = build_agent(ScriptedModel(AIMessage(content="42")), make_tools(db, embedder))
    monkeypatch.setattr(main, "get_agent", lambda: agent)

    response = client.post("/api/ask", json={"question": "How many?"})

    assert events_from(response) == [{"type": "answer", "text": "42"}]


def test_errors_do_not_leak_secrets(client, monkeypatch):
    def broken():
        raise RuntimeError("could not reach mongodb+srv://admin:hunter2@cluster")

    monkeypatch.setattr(main, "get_agent", broken)

    response = client.post("/api/ask", json={"question": "How many?"})

    assert "hunter2" not in response.text
    assert events_from(response)[0]["type"] == "error"


@pytest.mark.parametrize(
    "error, expected",
    [
        (RuntimeError("429 RESOURCE_EXHAUSTED"), "limit"),
        (RuntimeError("503 UNAVAILABLE"), "overloaded"),
        (TimeoutError("The read operation timed out"), "too long"),
        (KeyError("surprise"), "KeyError"),
    ],
)
def test_explains_what_went_wrong(error, expected):
    assert expected in main.friendly_error(error)


def test_reports_missing_settings(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY")

    assert client.get("/api/health").json() == {"ready": False, "missing": ["GOOGLE_API_KEY"]}
    assert client.post("/api/ask", json={"question": "How many?"}).status_code == 503


def test_limits_how_often_one_visitor_can_ask(client, monkeypatch):
    monkeypatch.setattr(main.config, "RATE_LIMIT_PER_HOUR", 0)

    assert client.post("/api/ask", json={"question": "How many?"}).status_code == 429


def test_overview_returns_full_weeks_that_show_the_stockout(client, db, monkeypatch):
    monkeypatch.setattr(main, "get_db", lambda: db)

    weeks = {w["week"]: w["revenue"] for w in client.get("/api/overview").json()["weeks"]}

    assert len(weeks) == 25
    assert weeks["2026-04-06"] < 0.9 * weeks["2026-03-30"]
