/** A live diagram of the agent: which part is working and where information is flowing. */
const NODES = {
  question: { x: 62, y: 100, width: 100, label: "Question" },
  agent: { x: 232, y: 100, width: 110, label: "Agent" },
  data: { x: 420, y: 38, width: 144, label: "Sales data" },
  docs: { x: 420, y: 162, width: 144, label: "Documents" },
  answer: { x: 578, y: 100, width: 100, label: "Answer" },
};

const EDGES = {
  question: "M112,100 L177,100",
  data: "M287,88 C322,88 312,38 348,38",
  docs: "M287,112 C322,112 312,162 348,162",
  answer: "M287,100 L528,100",
};

const nodeFor = (tool) => (tool === "query_sales" ? "data" : "docs");

function activity(run) {
  if (!run.running || run.answer || run.error) return {};
  const waiting = run.steps.find((s) => !s.output);
  if (waiting) return { node: nodeFor(waiting.tool), edge: nodeFor(waiting.tool) };
  const last = run.steps.at(-1);
  // A result is on its way back to the agent, so the line flows in reverse.
  if (last) return { node: "agent", edge: nodeFor(last.tool), back: true };
  return { node: "agent", edge: "question" };
}

export default function AgentFlow({ run }) {
  const { node: activeNode, edge: activeEdge, back } = activity(run);
  const queries = run.steps.filter((s) => s.tool === "query_sales").length;
  const searches = run.steps.length - queries;

  const used = { question: true, data: queries > 0, docs: searches > 0, answer: Boolean(run.answer) };
  const detail = {
    question: "asked",
    agent: run.answer ? "done" : run.error ? "stopped" : "thinking",
    data: queries ? `${queries} ${queries === 1 ? "query" : "queries"}` : "MongoDB",
    docs: searches ? `${searches} ${searches === 1 ? "search" : "searches"}` : "RAG search",
    answer: run.answer ? "ready" : "waiting",
  };

  return (
    <div className="flow card" data-tilt="6">
      <svg viewBox="0 0 640 200" role="img" aria-label={`Agent progress: ${queries} queries and ${searches} searches so far`}>
        {Object.entries(EDGES).map(([key, path]) => (
          <path
            key={key}
            d={path}
            className={`edge ${used[key] ? "used" : ""} ${activeEdge === key ? "active" : ""} ${activeEdge === key && back ? "back" : ""}`}
          />
        ))}
        {Object.entries(NODES).map(([key, { x, y, width, label }]) => (
          <g key={key} className={`node ${key === "agent" || used[key] ? "used" : ""} ${activeNode === key ? "active" : ""}`}>
            <rect x={x - width / 2} y={y - 26} width={width} height={52} rx={14} />
            <text x={x} y={y - 3} className="node-label">
              {label}
            </text>
            <text x={x} y={y + 15} className="node-detail">
              {detail[key]}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
