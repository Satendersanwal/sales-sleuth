# 🔎 SalesSleuth

**[Live demo →](https://sales-sleuth-two.vercel.app)**

**An AI agent that answers "why did sales drop?"** It writes its own database queries to find *what* happened, then searches company documents to find out *why*.

Ask it *"Why did sales drop in April?"* and it has to:

1. query the orders to confirm the drop and work out which products caused it,
2. search the company's reports for an explanation,
3. answer with the numbers and the document it relied on.

You can watch every step as it happens: each query it writes, each result, and each document it reads.

## How it works

```mermaid
flowchart LR
    Q([Your question]) --> A{Agent<br/>Gemini + LangGraph}
    A -- writes a query --> D[(Orders<br/>MongoDB)]
    D -- rows, or an error to fix --> A
    A -- searches by meaning --> V[(Company documents<br/>Atlas Vector Search)]
    V -- matching passages --> A
    A --> R([Answer with evidence])
```

| Part | What it does | Code |
|---|---|---|
| **Agent** | A LangGraph loop: the model picks a tool, reads the result, and decides what to do next, for up to 8 rounds. | [`app/agent.py`](app/agent.py) |
| **RAG** | Documents are split by section, embedded with Gemini and searched with Atlas Vector Search. | [`app/rag.py`](app/rag.py) |
| **Query tool** | The model writes MongoDB aggregation pipelines. If one fails, it sees the error and tries again. | [`app/safe_query.py`](app/safe_query.py) |
| **API** | FastAPI streams each step to the browser as server-sent events. | [`app/main.py`](app/main.py) |
| **Interface** | React, with a live diagram of the agent and a clickable revenue chart. | [`frontend/src`](frontend/src) |

## Design decisions

**Two sources, because neither is enough alone.** Retrieval can't add up 6,000 orders, and a database query can't tell you a supplier shipment was stuck at customs. The agent uses queries for numbers and documents for reasons.

**An agent, not a fixed pipeline.** A "why" question needs follow-ups that depend on earlier results: first *which month*, then *which product*, then *what happened to that product*.

**Model-written queries are treated as untrusted input.** Anyone can type "delete all orders" into the box. Only an allow-list of read-only stages can run: no `$out`, `$merge`, `$lookup` or server-side JavaScript. Results are capped at 50 rows with a 5 second timeout.

**Errors go back to the model.** A rejected or broken query is returned as a tool result, so the agent corrects itself instead of failing the whole request.

**Search degrades gracefully.** While the Atlas vector index is still building, search falls back to cosine similarity computed in Python.

## The data

A made-up electronics store with 6,376 orders from January to June 2026, generated with a fixed seed. A few events are hidden in it, each explained by one of the documents in [`data/docs`](data/docs), so every "why" question has a checkable answer.

## Run it locally

You need Python 3.10+, Node 20+, a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/Satendersanwal/sales-sleuth.git
cd sales-sleuth

python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env            # then fill in MONGODB_URI and GOOGLE_API_KEY
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The sample orders and document embeddings are created automatically on first use.

## Tests

```bash
pytest
```

The tests use an in-memory database and a scripted model, so they need no keys or network. They cover the query guard, the agent's self-correction, retrieval, the API and the evaluation's scoring.

## Evaluation

```bash
python -m evals.run             # add --resume to continue after a rate limit
```

30 questions with known answers, scored by code rather than by another model:

| Category | Questions | Passes when |
|---|---|---|
| Numbers | 12 | the figure matches what the data generator says |
| Documents | 7 | the answer states the fact in the document |
| Why | 8 | the answer names the real cause |
| Honesty | 3 | the agent admits it doesn't know |

It also reports how often the right document was retrieved.

## Deploy to Vercel

1. Import the whole repository in Vercel (not just `frontend`), with the preset set to **Other**. [`vercel.json`](vercel.json) describes the build.
2. Add two environment variables: `MONGODB_URI` and `GOOGLE_API_KEY`.
3. In Atlas, under **Network Access**, allow `0.0.0.0/0`, because Vercel's IP addresses change.
4. Deploy.

## Limitations

- The store and its documents are sample data.
- The limit of 20 questions per hour per visitor is kept in memory, so it resets when the server restarts. A real product would store it in the database.
- Each question is independent: the agent does not remember earlier ones.
