"""Fakes that stand in for Gemini and Atlas, so tests need no keys or network."""
import hashlib
import itertools
import re

import mongomock
import pytest
from langchain_core.messages import AIMessage

from app.db import seed_orders
from app.rag import index_documents


class FakeEmbedder:
    """Bag-of-words vectors: texts sharing words end up close together."""

    def _embed(self, text):
        vector = [0.0] * 256
        for word in re.findall(r"[a-z]+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1.0
        return vector

    def documents(self, texts):
        return [self._embed(t) for t in texts]

    def query(self, text):
        return self._embed(text)


class ScriptedModel:
    """Replays a fixed list of replies in place of the real model."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.seen.append(list(messages))
        return self.replies.pop(0)


_call_ids = itertools.count()


def call(tool, **args):
    return AIMessage(content="", tool_calls=[{"name": tool, "args": args, "id": f"call-{next(_call_ids)}"}])


@pytest.fixture(scope="session")
def db():
    database = mongomock.MongoClient()["test"]
    seed_orders(database)
    index_documents(database, FakeEmbedder())
    return database


@pytest.fixture
def embedder():
    return FakeEmbedder()
