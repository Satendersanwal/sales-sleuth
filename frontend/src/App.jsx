import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ask, getJson } from "./api.js";
import AgentFlow from "./components/AgentFlow.jsx";
import ParticleSphere from "./components/ParticleSphere.jsx";
import RevenueChart from "./components/RevenueChart.jsx";
import ScrollStatement from "./components/ScrollStatement.jsx";
import Step from "./components/Step.jsx";
import { formatDay } from "./format.js";
import { useTilt } from "./useTilt.js";

const REPO = "https://github.com/Satendersanwal/sales-sleuth";

const EXAMPLES = [
  "Why did sales drop in April?",
  "What happened to payments in mid-March?",
  "Why did refunds go up in February?",
  "Did the May sale actually increase revenue?",
  "Why are Smart Watch orders falling in June?",
  "Which region earned the most revenue?",
];

const HOW_IT_WORKS = [
  ["Plans", "The model reads your question and decides what it needs to find out."],
  ["Queries", "It writes its own MongoDB queries. Only read-only operations are allowed to run."],
  ["Reads", "It searches company reports by meaning to find the cause behind the numbers."],
  ["Explains", "You get a short answer, with the evidence and the documents it relied on."],
];

function applyEvent(run, event) {
  switch (event.type) {
    case "tool_call":
      return { ...run, steps: [...run.steps, { ...event, output: null }] };
    case "tool_result":
      return { ...run, steps: run.steps.map((s) => (s.id === event.id ? { ...s, output: event.output } : s)) };
    case "answer":
      return { ...run, answer: event.text };
    case "error":
      return { ...run, error: event.message };
    default:
      return run;
  }
}

export default function App() {
  const [question, setQuestion] = useState("");
  const [run, setRun] = useState(null);
  const [weeks, setWeeks] = useState(null);
  const [notice, setNotice] = useState("");
  const controller = useRef(null);
  const input = useRef(null);
  useTilt();

  useEffect(() => {
    getJson("/api/health")
      .then(({ ready, missing }) => {
        if (!ready) setNotice(`The server isn't set up yet. Missing: ${missing.join(", ")}`);
      })
      .catch(() => setNotice("Can't reach the server."));
    getJson("/api/overview")
      .then((data) => setWeeks(data.weeks))
      .catch(() => {}); // The chart is optional; the notice above covers setup problems.
  }, []);

  async function investigate(text) {
    const asked = text.trim();
    if (asked.length < 3) return;
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setQuestion(asked);
    setRun({ question: asked, steps: [], answer: "", error: "", running: true });

    // Ignore anything that arrives for a question the user has already replaced.
    const update = (change) => controller.current === current && setRun(change);
    try {
      await ask(asked, (event) => update((r) => applyEvent(r, event)), current.signal);
    } catch (error) {
      if (error.name !== "AbortError") update((r) => ({ ...r, error: error.message }));
    } finally {
      update((r) => ({ ...r, running: false }));
    }
  }

  function reset() {
    controller.current?.abort();
    controller.current = null;
    setRun(null);
    setQuestion("");
  }

  function askAboutWeek(week) {
    setQuestion(`Why did sales change in the week of ${formatDay(week)}?`);
    input.current.focus();
    input.current.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  return (
    <div className="page">
      <ParticleSphere busy={Boolean(run?.running)} dim={Boolean(run)} />
      <header className="top">
        <button className="brand" onClick={reset}>
          <span aria-hidden="true">🔎</span> SalesSleuth
        </button>
        <a href={REPO} target="_blank" rel="noreferrer">
          GitHub ↗
        </a>
      </header>

      <main>
        <section className={run ? "hero compact" : "hero"}>
          <span className="eyebrow">
            <i /> AI agent · RAG · LangGraph
          </span>
          <h1>
            {["Ask", "your", "sales", "data"].map((word, i) => (
              <span key={word} className="word" style={{ "--i": i }}>
                {word}{" "}
              </span>
            ))}
            <em className="word" style={{ "--i": 4 }}>
              why?
            </em>
          </h1>
          <p>An AI agent that queries the numbers, reads the company reports, and tells you what happened.</p>

          <form
            className="ask"
            onSubmit={(e) => {
              e.preventDefault();
              investigate(question);
            }}
          >
            <input
              ref={input}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Why did sales drop in April?"
              aria-label="Your question"
              maxLength={300}
            />
            <button type="submit" disabled={run?.running || question.trim().length < 3}>
              {run?.running ? "Investigating…" : "Investigate"}
            </button>
          </form>

          <div className="chips">
            {EXAMPLES.map((example, i) => (
              <button key={example} style={{ "--i": i }} onClick={() => investigate(example)} disabled={run?.running}>
                {example}
              </button>
            ))}
          </div>
          {notice && <p className="notice">{notice}</p>}
          {!run && (
            <span className="scroll-cue" aria-hidden="true">
              Scroll
            </span>
          )}
        </section>

        {!run && (
          <>
            {weeks && <RevenueChart weeks={weeks} onPick={askAboutWeek} />}
            <ScrollStatement text="Dashboards tell you what happened. SalesSleuth tells you why, and shows you the proof." />
            <section className="how">
              {HOW_IT_WORKS.map(([title, text], i) => (
                <article key={title} className="card" data-tilt="18">
                  <span className="number">{i + 1}</span>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </article>
              ))}
            </section>
          </>
        )}

        {run && (
          <section className="investigation" aria-live="polite">
            <div className="investigation-head">
              <h2>{run.question}</h2>
              <button className="link" onClick={reset}>
                ← Back to the chart
              </button>
            </div>

            <AgentFlow run={run} />

            <ol className="steps">
              {run.steps.map((step) => (
                <Step key={step.id} step={step} />
              ))}
            </ol>

            {run.running && !run.answer && <p className="thinking">The agent is thinking…</p>}

            {run.answer && (
              <article className="answer card" data-tilt="3">
                <h3>Answer</h3>
                <Markdown remarkPlugins={[remarkGfm]}>{run.answer}</Markdown>
              </article>
            )}

            {run.error && (
              <div className="failure" role="alert">
                <p>{run.error}</p>
                <button onClick={() => investigate(run.question)}>Try again</button>
              </div>
            )}
          </section>
        )}
      </main>

      <footer>Sample data: a made-up electronics store, January to June 2026.</footer>
    </div>
  );
}
