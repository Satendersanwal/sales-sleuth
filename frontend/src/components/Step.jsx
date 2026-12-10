import QueryResult from "./QueryResult.jsx";

function prettyQuery(pipeline) {
  try {
    return JSON.stringify(typeof pipeline === "string" ? JSON.parse(pipeline) : pipeline, null, 2);
  } catch {
    return String(pipeline);
  }
}

export default function Step({ step }) {
  const isQuery = step.tool === "query_sales";
  const { output } = step;
  const state = !output ? "pending" : output.error ? "failed" : "done";

  return (
    <li className={`step card ${state}`} data-tilt="3">
      <div className="step-head">
        <span className="badge">{isQuery ? "Query" : "Search"}</span>
        <h3>{isQuery ? "Looked at the sales data" : `Searched documents for “${step.input.query}”`}</h3>
        <span className="status">{state === "pending" ? "running…" : state === "failed" ? "✗ failed" : "✓ done"}</span>
      </div>

      {isQuery && (
        <details>
          <summary>MongoDB query written by the agent</summary>
          <pre>{prettyQuery(step.input.pipeline)}</pre>
        </details>
      )}

      {output?.error && <p className="step-error">{output.error} The agent reads this error and tries again.</p>}
      {output?.rows && <QueryResult rows={output.rows} />}

      {output?.matches && (
        <ul className="matches">
          {output.matches.map((match, i) => (
            <li key={i}>
              <details>
                <summary>
                  <span className="source">📄 {match.source}</span>
                  <span className="score">relevance {Number(match.score).toFixed(2)}</span>
                </summary>
                <p>{match.text}</p>
              </details>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}
