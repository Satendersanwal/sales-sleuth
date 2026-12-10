/** Weekly revenue. Clicking a week turns it into a question for the agent. */
import { useEffect, useRef, useState } from "react";
import { formatDay, formatMonth, formatRupees, formatShortRupees } from "../format.js";

const HEIGHT = 240;
const PAD = { top: 16, right: 16, bottom: 28, left: 52 };
const TICK = 200000; // two lakh rupees

function useWidth() {
  const ref = useRef(null);
  const [width, setWidth] = useState(600);
  useEffect(() => {
    if (!ref.current) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

export default function RevenueChart({ weeks, onPick }) {
  const [ref, width] = useWidth();
  const [active, setActive] = useState(null);
  const [asTable, setAsTable] = useState(false);

  const max = Math.ceil(Math.max(...weeks.map((w) => w.revenue)) / TICK) * TICK || TICK;
  const ticks = Array.from({ length: max / TICK + 1 }, (_, i) => i * TICK);
  const plotWidth = Math.max(width - PAD.left - PAD.right, 1);
  const x = (i) => PAD.left + (i / (weeks.length - 1)) * plotWidth;
  const y = (value) => PAD.top + (1 - value / max) * (HEIGHT - PAD.top - PAD.bottom);

  const line = weeks.map((w, i) => `${i ? "L" : "M"}${x(i)},${y(w.revenue)}`).join("");
  const area = `${line}L${x(weeks.length - 1)},${y(0)}L${x(0)},${y(0)}Z`;
  const months = weeks.map((w, i) => ({ ...w, i })).filter((w) => w.i === 0 || w.week.slice(5, 7) !== weeks[w.i - 1].week.slice(5, 7));

  const nearest = (event) => {
    const left = event.clientX - event.currentTarget.getBoundingClientRect().left;
    const index = Math.round(((left - PAD.left) / plotWidth) * (weeks.length - 1));
    return Math.min(Math.max(index, 0), weeks.length - 1);
  };

  function onKeyDown(event) {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (move) {
      event.preventDefault();
      setActive((i) => Math.min(Math.max((i ?? 0) + move, 0), weeks.length - 1));
    } else if (event.key === "Enter" && active !== null) {
      onPick(weeks[active].week);
    }
  }

  const point = active === null ? null : weeks[active];

  return (
    <section className="revenue card" data-tilt="3">
      <div className="chart-head">
        <div>
          <h3>Revenue by week</h3>
          <p>Spot something odd? Click that week to ask about it.</p>
        </div>
        <button className="link" onClick={() => setAsTable(!asTable)}>
          {asTable ? "Show chart" : "Show table"}
        </button>
      </div>

      <div ref={ref} className="plot">
        {asTable ? (
          <div className="table-wrap tall">
            <table>
              <thead>
                <tr>
                  <th>Week of</th>
                  <th>Revenue</th>
                </tr>
              </thead>
              <tbody>
                {weeks.map((w) => (
                  <tr key={w.week}>
                    <td>
                      <button className="link" onClick={() => onPick(w.week)}>
                        {formatDay(w.week)}
                      </button>
                    </td>
                    <td className="numeric">{formatRupees(w.revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <>
            <svg
              width={width}
              height={HEIGHT}
              tabIndex={0}
              role="img"
              aria-label="Weekly revenue line chart. Use the arrow keys to move between weeks and Enter to ask about one."
              onPointerMove={(e) => setActive(nearest(e))}
              onPointerLeave={() => setActive(null)}
              onClick={(e) => onPick(weeks[nearest(e)].week)}
              onKeyDown={onKeyDown}
            >
              {ticks.map((t) => (
                <g key={t}>
                  <line x1={PAD.left} x2={width - PAD.right} y1={y(t)} y2={y(t)} className="grid" />
                  <text x={PAD.left - 8} y={y(t) + 4} textAnchor="end" className="tick">
                    {t ? formatShortRupees(t) : "0"}
                  </text>
                </g>
              ))}
              {months.map((m) => (
                <text key={m.week} x={x(m.i)} y={HEIGHT - 8} textAnchor={m.i ? "middle" : "start"} className="tick">
                  {formatMonth(m.week)}
                </text>
              ))}
              <path d={area} className="area" />
              <path d={line} className="line" pathLength="1" />
              {point && (
                <>
                  <line x1={x(active)} x2={x(active)} y1={PAD.top} y2={y(0)} className="crosshair" />
                  <circle cx={x(active)} cy={y(point.revenue)} r={5} className="dot" />
                </>
              )}
            </svg>
            {point && (
              <div className="tooltip" style={{ left: Math.min(Math.max(x(active), 80), width - 80), top: y(point.revenue) }}>
                <strong>{formatRupees(point.revenue)}</strong>
                <span>week of {formatDay(point.week)}</span>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
}
