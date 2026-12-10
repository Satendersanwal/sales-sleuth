<div align="center">

# 🔎 SalesSleuth

### An AI agent that answers *"why did sales drop?"*

It writes its own database queries to find **what** happened, then reads company reports to find out **why**.

[![Live demo](https://img.shields.io/badge/Live_demo-Try_it_now-338ced?style=for-the-badge&logo=vercel&logoColor=white)](https://sales-sleuth-two.vercel.app)

**https://sales-sleuth-two.vercel.app**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-8E75B2?logo=googlegemini&logoColor=white)
![MongoDB Atlas](https://img.shields.io/badge/MongoDB_Atlas-47A248?logo=mongodb&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)

<img src="docs/demo.webp" alt="SalesSleuth investigating why sales dropped in April" width="880">

</div>

## What it does

Ask *"Why did sales drop in April?"* and the agent:

1. **queries** 6,376 orders to confirm the drop,
2. **searches** the company's reports for an explanation,
3. **answers** with the figures and the document it relied on: *Wireless Earbuds were out of stock from 6 to 19 April because a supplier shipment was held at customs.*

Every step is shown live: the query it wrote, the rows that came back and the documents it read.

## Screenshots

| A 3D opening that follows your cursor | Click any week to investigate it |
|---|---|
| ![Home page](docs/home.jpg) | ![Weekly revenue chart](docs/chart.jpg) |
| **Watch the agent work** | **An answer with its evidence** |
| ![Agent diagram and query results](docs/agent.jpg) | ![Retrieved documents and final answer](docs/answer.jpg) |

## Accuracy

30 questions with known answers, run against the live app with Gemini 3.5 Flash-Lite. Code does the scoring, not another model.

| Category | Passes when | Score |
|---|---|---|
| Numbers | the figure matches the data | **12 / 12** |
| Documents | the answer states the fact in the document | **7 / 7** |
| Why | the answer names the real cause | **8 / 8** |
| Honesty | the agent admits it doesn't know | **3 / 3** |
| **Total** | | **30 / 30** |

The right document was retrieved for all 15 questions that needed one, and the median answer took 11 seconds. Every answer is saved in [`evals/results.json`](evals/results.json).

This is a small, clean dataset written for the project, so the score shows that the whole pipeline works, not how it would do on messy real-world data.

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
| **Interface** | React. The 3D particle sphere is plain canvas maths, with no 3D library. | [`frontend/src`](frontend/src) |

## Design decisions

**Two sources, because neither is enough alone.** Retrieval can't add up 6,000 orders, and a database query can't tell you a supplier shipment was stuck at customs. The agent uses queries for numbers and documents for reasons.

**An agent, not a fixed pipeline.** A "why" question needs follow-ups that depend on earlier results: first *which month*, then *which product*, then *what happened to that product*.

**Model-written queries are treated as untrusted input.** Anyone can type "delete all orders" into the box. Only an allow-list of read-only stages can run: no `$out`, `$merge`, `$lookup` or server-side JavaScript. Results are capped at 50 rows with a 5 second timeout.

**Errors go back to the model.** A rejected or broken query is returned as a tool result, so the agent corrects itself instead of failing the whole request. It is also told when results were cut off, so it doesn't draw conclusions from half the data.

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

## Run the evaluation

```bash
python -m evals.run                                          # with your keys in .env
python -m evals.run --url https://sales-sleuth-two.vercel.app   # against the live app
```

Add `--resume` to continue after hitting a rate limit.

## Deploy to Vercel

1. Import the whole repository in Vercel (not just `frontend`), with the preset set to **Other**. [`vercel.json`](vercel.json) describes the build.
2. Add two environment variables: `MONGODB_URI` and `GOOGLE_API_KEY`.
3. In Atlas, under **Network Access**, allow `0.0.0.0/0`, because Vercel's IP addresses change.
4. Deploy.

## Limitations

- The store and its documents are sample data.
- The limit of 20 questions per hour per visitor is kept in memory, so it resets when the server restarts. A real product would store it in the database.
- Each question is independent: the agent does not remember earlier ones.
- The free Gemini tier has daily limits, so a busy day can pause the demo.
