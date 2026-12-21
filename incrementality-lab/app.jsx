import React, { useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import { analyze, studies } from "./model.mjs";

const num = (x) => Math.round(x).toLocaleString("en-US");
const usd = (x) => (x < 0 ? "−$" : "$") + num(Math.abs(x));
const ratio = (x) => x.toFixed(2) + "×";
const pct = (x) => (100 * x).toFixed(1) + "%";
function Chart({ i, s, r }) {
  const [hover, set] = useState(null);
  const geo = i === 2,
    did = i === 3;
  const label = (k) => (geo ? "P" + (k + 1) : "W" + (k + 1));
  const values = s.actual.concat(r.baseline);
  const step = Math.ceil((Math.max(...values) - Math.min(...values)) / 75) * 25;
  const floor = Math.floor(Math.min(...values) / step) * step;
  const x = (k) => 52 + k * 82,
    y = (v) => 192 - ((v - floor) / step) * 42;
  const points = (a) => a.map((v, k) => x(k) + "," + y(v)).join(" ");
  return (
    <section className="chart">
      <div className="row">
        <h3>
          {geo
            ? "Store orders by market pair"
            : did
              ? "Weekly orders"
              : "Buyers by weekly cohort"}
        </h3>
        <small>{geo ? "4 weeks" : "8 weeks"}</small>
      </div>
      <div className="legend">
        <b /> {i < 2 ? "Assigned to CTV" : "CTV markets"} <b />
        {did ? "Expected without CTV" : geo ? "Matched control" : "Control"}
      </div>
      <svg
        viewBox="0 0 660 228"
        role="img"
        aria-label="Study outcomes. Exact counts available in methodology."
      >
        {did && (
          <>
            <rect x="339" width="314" y="3" height="190" fill="#eff7ff" />
            <text x="349" y="17">
              CTV starts
            </text>
          </>
        )}
        {[0, 1, 2, 3, 4].map((j) => (
          <g key={j}>
            <path d={"M45 " + (192 - j * 42) + "h607"} stroke="#e2eaf3" />
            <text textAnchor="end" x="38" y={196 - j * 42}>
              {num(floor + j * step)}
            </text>
          </g>
        ))}
        {!geo && (
          <>
            <polygon
              points={
                points(s.actual) +
                " " +
                points(r.baseline).split(" ").reverse().join(" ")
              }
              fill="#dceeff"
            />
            {[s.actual, r.baseline].map((a, j) => (
              <polyline
                key={j}
                points={points(a)}
                fill="none"
                stroke={j ? "#7487a2" : "#0066de"}
                strokeWidth="3"
                strokeDasharray={j ? "6 5" : ""}
              />
            ))}
          </>
        )}
        {s.actual.map((v, k) => (
          <g
            key={k}
            onMouseEnter={() => set(k)}
            onMouseLeave={() => set(null)}
            onClick={() => set(k)}
          >
            {geo && (
              <line
                x1={x(k)}
                x2={x(k)}
                y1={y(v)}
                y2={y(r.baseline[k])}
                stroke="#b6d9ff"
                strokeWidth="10"
              />
            )}
            {[v, r.baseline[k]].map((t, j) => (
              <circle
                key={j}
                cx={x(k)}
                cy={y(t)}
                r="5"
                stroke="white"
                strokeWidth="2"
                fill={j ? "#7487a2" : "#0066de"}
              />
            ))}
            <text x={x(k)} y="218" textAnchor="middle">
              {label(k)}
            </text>
            <rect x={x(k) - 31} width="62" height="222" fill="transparent" />
          </g>
        ))}
        {hover !== null && (
          <g
            pointerEvents="none"
            transform={"translate(" + Math.min(495, x(hover)) + ",32)"}
          >
            <rect width="154" height="33" rx="7" fill="#06245b" />
            <text x="10" y="21" style={{ fill: "white" }}>
              {label(hover)} · {num(s.actual[hover])} vs{" "}
              {num(r.baseline[hover])}
            </text>
          </g>
        )}
      </svg>
      <div className="finding">
        <strong>What changed? </strong>
        {i === 3
          ? "Orders rose by 1,300. The comparison region gained 800, leaving an estimated 500 extra orders."
          : num(r.a) +
            " " +
            (geo ? "orders" : "buyers") +
            " compared with " +
            num(r.b) +
            " in control. " +
            (i === 1
              ? "The interval includes zero, so the data are consistent with no lift."
              : geo
                ? "All eight treated markets beat their matches."
                : "That’s " +
                  pct(r.a / 200000) +
                  " versus " +
                  pct(r.b / 200000) +
                  " across equally sized groups.")}
      </div>
    </section>
  );
}
function Slider({ title, min, max, step = 1, value, set, format }) {
  return (
    <label>
      {title}
      <strong>{format(value)}</strong>
      <input
        type="range"
        {...{ min, max, step, value }}
        onChange={(e) => set(+e.target.value)}
      />
    </label>
  );
}
function Study({ i }) {
  const s = studies[i],
    dialog = useRef(null);
  const [cost, C] = useState(s.cost),
    [value, V] = useState(s.value),
    [margin, M] = useState(s.margin);
  const [share, S] = useState(25),
    [retention, R] = useState(80);
  const r = analyze(i, cost, value, margin, share, retention);
  const { effect, radius, profit, status, low, high } = r;
  const interval =
    radius === null
      ? "Uncertainty unavailable"
      : "95% CI  " + num(effect - radius) + " to " + num(effect + radius);
  const reason =
    i === 3
      ? "Two regions give a directional estimate. Replicate before increasing spend."
      : high < 0
        ? "Even the upper estimate falls short of media cost. Move the next test to a different audience."
        : low <= 0
          ? "The profit interval crosses break-even. Keep expansion on hold until the result is clearer."
          : status === "Hold"
            ? "The next dollar is expected to fall at or below break-even."
            : "Even the lower profit estimate clears media cost. Test a limited increase and measure again.";
  const unit = i < 2 ? "buyers" : "orders";
  return (
    <>
      <div className="intro">
        <div>
          <div className="eyebrow">
            {s.category} &nbsp; / &nbsp; Study 0{i + 1}
          </div>
          <h2>{s.title}</h2>
          <p>{s.question}</p>
        </div>
        <button className="outline" onClick={() => dialog.current.showModal()}>
          View methodology ↗
        </button>
      </div>
      <div className="metrics">
        {[
          [
            "Relative lift",
            "+" + pct(effect / r.b),
            i === 3 ? "Against expected orders" : "Compared with control",
          ],
          ["Incremental " + unit, "+" + num(effect), interval],
          [
            "Incremental ROAS",
            ratio(r.revenue / cost),
            ratio(100 / margin) + " to break even",
          ],
          [
            "Net contribution",
            usd(profit),
            "After " + usd(cost) + " media spend",
          ],
        ].map(([l, v, t]) => (
          <div key={l}>
            {l}
            <strong>{v}</strong>
            <small>{t}</small>
          </div>
        ))}
      </div>
      <div className="grid">
        <div>
          <Chart {...{ i, s, r }} />
          <section className="inputs">
            <div className="row">
              <h3>Study economics</h3>
              <button
                onClick={() => {
                  C(s.cost);
                  V(s.value);
                  M(s.margin);
                  S(25);
                  R(80);
                }}
              >
                Reset all ↺
              </button>
            </div>
            <div className="sliders">
              <Slider
                title="Media spend"
                min={5000}
                max={120000}
                step={1000}
                value={cost}
                set={C}
                format={usd}
              />
              <Slider
                title="Order value"
                min={20}
                max={400}
                step={5}
                value={value}
                set={V}
                format={usd}
              />
              <Slider
                title="Margin"
                min={10}
                max={80}
                value={margin}
                set={M}
                format={(v) => v + "%"}
              />
            </div>
          </section>
        </div>
        <aside>
          <div className="eyebrow">Budget decision</div>
          <h2>{status}</h2>
          <p>{reason}</p>
          <div className="rule" />
          <Slider
            title="Profit to reinvest"
            min={5}
            max={50}
            step={5}
            value={share}
            set={S}
            format={(v) => v + "%"}
          />
          <Slider
            title="ROAS retained at scale"
            min={10}
            max={100}
            step={5}
            value={retention}
            set={R}
            format={(v) => v + "%"}
          />
          <div className="result">
            Additional test budget<strong>{usd(r.budget)}</strong>
            <div className="row">
              Modeled marginal ROAS <b>{ratio(r.marginal)}</b>
            </div>
            <div className="row">
              Projected extra profit <b>{usd(r.forecast)}</b>
            </div>
          </div>
          <button
            className="yellow"
            onClick={() => document.querySelector("#brief").showModal()}
          >
            Open decision brief <span>→</span>
          </button>
        </aside>
      </div>
      <footer>
        Illustrative results only · Sliders model assumptions with fixed study
        counts. No budget is placed.
      </footer>
      <dialog ref={dialog}>
        <Close />
        <div className="eyebrow">Study design</div>
        <h2>{s.name}</h2>
        <p>{s.design}</p>
        <h3>How to read the estimate</h3>
        <p>
          {i < 2
            ? "Each weekly cohort contains 25,000 distinct households per arm with 14 days to purchase. One order per buyer. Subtract control conversion rate from treatment rate and multiply by 200,000. Use an unpooled normal 95% interval for independent proportions."
            : i === 2
              ? "Sum the eight within-pair differences. The approximate 95% interval uses a paired t statistic with seven degrees of freedom, scaled from the mean to the total."
              : "Treated orders moved from 3,800 to 5,100. Comparison orders moved from 3,000 to 3,800. The estimate is (5,100 − 3,800) − (3,800 − 3,000) = 500."}
        </p>
        <h3>What could bias the result?</h3>
        <p>{s.risk}</p>
        <table>
          <thead>
            <tr>
              <th>{i === 2 ? "Pair" : "Week"}</th>
              <th>Treated</th>
              <th>Control</th>
              {i === 3 && <th>Expected</th>}
            </tr>
          </thead>
          <tbody>
            {s.actual.map((v, k) => (
              <tr key={k}>
                <td>{k + 1}</td>
                <td>{num(v)}</td>
                <td>{num(s.control[k])}</td>
                {i === 3 && <td>{num(r.baseline[k])}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </dialog>
      <dialog id="brief">
        <Close />
        <div className="eyebrow">{s.name} / Decision brief</div>
        <h2>
          {status} · {usd(r.budget)} in new spend
        </h2>
        <h3>{s.title}</h3>
        <p>
          We estimate {num(effect)} extra {unit} ({interval}). At {usd(value)}{" "}
          per order, that’s {usd(r.revenue)} in extra revenue. At {margin}%
          margin, subtracting {usd(cost)} in spend leaves {usd(profit)} in
          contribution.{" "}
          {low !== null
            ? "Approximate 95% range at fixed economics is " +
              usd(low) +
              " to " +
              usd(high) +
              "."
            : ""}
        </p>
        <h3>Why this decision?</h3>
        <p>
          {reason} {s.next}
        </p>
        <h3>How we size the next test</h3>
        <p>
          Require a positive lower 95% contribution bound and modeled marginal
          ROAS above {ratio(100 / margin)}. Otherwise release $0. If both pass,
          allocate {share}% of estimated net contribution, rounded down to whole
          dollars.
        </p>
        <p>
          At {retention}% of historical iROAS, each new dollar returns{" "}
          {ratio(r.marginal)} in revenue. The proposed {usd(r.budget)} would add{" "}
          {usd(r.forecast)} after costs. This is a scenario assumption. Confirm
          test power and stop expansion if marginal returns fall below
          break-even.
        </p>
        <button className="outline" onClick={() => window.print()}>
          Print brief
        </button>
      </dialog>
    </>
  );
}
function Close() {
  return (
    <button
      aria-label="Close"
      className="close"
      onClick={(e) => e.target.closest("dialog").close()}
    >
      ×
    </button>
  );
}
function App() {
  const [i, set] = useState(0);
  return (
    <>
      <header>
        <div className="row wrap">
          <div className="brand">
            <i />
            <i />
            <i />
            Incrementality Lab
          </div>
          <span className="badge">Synthetic data</span>
        </div>
      </header>
      <main className="wrap">
        <nav>
          {studies.map((s, k) => (
            <button key={k} aria-pressed={i === k} onClick={() => set(k)}>
              {s.name}
            </button>
          ))}
        </nav>
        <Study key={i} i={i} />
      </main>
    </>
  );
}
createRoot(document.querySelector("#root")).render(<App />);
