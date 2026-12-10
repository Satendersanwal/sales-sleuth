/** Show query results in whichever form reads best: a single figure, bars, or a table. */
import { useState } from "react";
import { columnName, formatValue } from "../format.js";

const MAX_BARS = 12;
const MAX_TABLE_ROWS = 10;

/** Bars need a label for each row and exactly one number to compare. */
function toBars(rows) {
  if (rows.length < 2 || rows.length > MAX_BARS) return null;
  const keys = Object.keys(rows[0]);
  const labelKey =
    keys.includes("_id") && rows.every((r) => r._id !== null)
      ? "_id"
      : keys.find((k) => rows.every((r) => typeof r[k] === "string"));
  const measures = keys.filter((k) => k !== labelKey && rows.every((r) => typeof r[k] === "number" && r[k] >= 0));
  if (!labelKey || measures.length !== 1) return null;
  const [measure] = measures;
  return { measure, bars: rows.map((r) => ({ label: formatValue(r[labelKey]), value: r[measure] })) };
}

function Table({ rows }) {
  const columns = [...new Set(rows.flatMap((r) => Object.keys(r)))].filter((k) => rows.some((r) => r[k] !== null));
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c}>{columnName(c)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, MAX_TABLE_ROWS).map((row, i) => (
            <tr key={i}>
              {columns.map((c) => (
                <td key={c} className={typeof row[c] === "number" ? "numeric" : ""}>
                  {formatValue(row[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > MAX_TABLE_ROWS && <p className="more">+ {rows.length - MAX_TABLE_ROWS} more rows</p>}
    </div>
  );
}

export default function QueryResult({ rows }) {
  const [asTable, setAsTable] = useState(false);
  if (rows.length === 0) return <p className="more">No matching orders.</p>;

  const figures = Object.entries(rows[0]).filter(([key]) => key !== "_id");
  if (rows.length === 1 && figures.length > 0 && figures.every(([, v]) => typeof v === "number")) {
    return (
      <div className="figures">
        {figures.map(([key, value]) => (
          <div key={key}>
            <span>{columnName(key)}</span>
            <strong>{formatValue(value)}</strong>
          </div>
        ))}
      </div>
    );
  }

  const chart = toBars(rows);
  if (!chart) return <Table rows={rows} />;
  const max = Math.max(...chart.bars.map((b) => b.value), 1);

  return (
    <div>
      <div className="chart-head">
        <span>{columnName(chart.measure)}</span>
        <button className="link" onClick={() => setAsTable(!asTable)}>
          {asTable ? "Show chart" : "Show table"}
        </button>
      </div>
      {asTable ? (
        <Table rows={rows} />
      ) : (
        <ul className="bars">
          {chart.bars.map((bar, i) => (
            <li key={i}>
              <span className="bar-label">{bar.label}</span>
              <span className="bar-track">
                <span className="bar" style={{ width: `${(bar.value / max) * 100}%` }} />
              </span>
              <span className="bar-value">{formatValue(bar.value)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
