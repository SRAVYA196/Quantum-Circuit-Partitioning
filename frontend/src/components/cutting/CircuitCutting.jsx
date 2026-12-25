import { useState } from "react";
import { Scissors } from "lucide-react";
import { compareCutting, runCutting } from "../../services/cuttingApi.js";

const fmt = (v, d = 4) => (typeof v === "number" ? (Math.abs(v) >= 1e6 ? v.toExponential(2) : Number(v.toFixed(d)).toString()) : "-");

function ResultTable({ rows, best }) {
  return (
    <div style={{ overflowX: "auto" }}>
      <table className="qpart-cut-table">
        <thead>
          <tr><th>Strategy</th><th>Gate cuts</th><th>Wire cuts</th><th>Sampling overhead</th><th>Max qubits / subcircuit</th><th>Subcircuits</th><th>Experiments</th><th>Mean error</th><th>Fidelity</th><th>Time (s)</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => r.status === "failed" ? (
            <tr key={r.strategy}><td>{r.strategy}</td><td colSpan={9}>Not feasible: {r.error}</td></tr>
          ) : (
            <tr key={r.strategy} className={best === r.strategy ? "qpart-cut-best" : ""}>
              <td>{r.strategy}{best === r.strategy ? " (recommended)" : ""}</td>
              <td>{r.gate_cuts}</td><td>{r.wire_cuts}</td><td>{fmt(r.sampling_overhead, 1)}</td>
              <td>{r.max_qubits_per_subcircuit}</td><td>{r.subcircuit_count}</td><td>{r.experiment_circuits}</td>
              <td>{fmt(r.mean_abs_error)}</td><td>{fmt(r.fidelity)}</td><td>{fmt(r.runtime_seconds, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Details({ r }) {
  if (!r?.observables) return null;
  return (
    <div style={{ overflowX: "auto" }}>
      <h3>Reconstructed vs exact expectation values ({r.strategy} cut)</h3>
      <table className="qpart-cut-table">
        <thead><tr><th>Observable</th><th>Reconstructed</th><th>Exact</th><th>Error</th></tr></thead>
        <tbody>
          {r.observables.map((o, i) => (
            <tr key={o}><td><code>{o}</code></td><td>{fmt(r.reconstructed[i])}</td><td>{fmt(r.exact?.[i])}</td><td>{r.exact ? fmt(Math.abs(r.reconstructed[i] - r.exact[i])) : "-"}</td></tr>
          ))}
        </tbody>
      </table>
      <p className="qpart-page-note">Cuts: {r.cuts.map((c) => c.type).join(", ") || "none"}. Subcircuit sizes: {Object.values(r.subcircuit_qubits).join(", ")} qubits.</p>
    </div>
  );
}

export default function CircuitCutting({ qasm = "", onResult = () => {} }) {
  const [opts, setOpts] = useState({ maxQubits: 3, strategy: "gate", shots: 1024, numSamples: 200 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [single, setSingle] = useState(null);
  const [compare, setCompare] = useState(null);
  const set = (k) => (e) => setOpts({ ...opts, [k]: e.target.value });

  async function go(kind) {
    setBusy(true); setError("");
    try {
      if (kind === "run") { const r = await runCutting(qasm, opts); setSingle(r); setCompare(null); onResult({ strategy: r.strategy, gate_cuts: r.gate_cuts, wire_cuts: r.wire_cuts, overhead: r.sampling_overhead, fidelity: r.fidelity }); }
      else { const c = await compareCutting(qasm, opts); setCompare(c); setSingle(null); const b = c.results.find((x) => x.strategy === c.recommended_strategy); if (b) onResult({ strategy: b.strategy + " (best)", gate_cuts: b.gate_cuts, wire_cuts: b.wire_cuts, overhead: b.sampling_overhead, fidelity: b.fidelity }); }
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  return (
    <section className="qpart-analysis-graph">
      <header><Scissors size={17} /><div><h2>Run gate / wire circuit cutting</h2><p>Cut the circuit under a qubit limit, run the subcircuits on the simulator and reconstruct the result.</p></div></header>
      {!qasm.trim() ? <p className="qpart-page-note">Upload or paste a circuit first.</p> : (
        <>
          <div className="qpart-cut-form">
            <label>Max qubits per subcircuit<input type="number" min="1" value={opts.maxQubits} onChange={set("maxQubits")} /></label>
            <label>Strategy<select value={opts.strategy} onChange={set("strategy")}><option value="gate">Gate cut</option><option value="wire">Wire cut</option><option value="hybrid">Hybrid</option></select></label>
            <label>Shots<input type="number" min="1" value={opts.shots} onChange={set("shots")} /></label>
            <label>Samples<input type="number" min="1" value={opts.numSamples} onChange={set("numSamples")} /></label>
          </div>
          <div className="qpart-cut-actions">
            <button type="button" disabled={busy} onClick={() => go("run")}>{busy ? "Running..." : "Run selected strategy"}</button>
            <button type="button" disabled={busy} onClick={() => go("compare")}>{busy ? "Running..." : "Compare gate / wire / hybrid"}</button>
          </div>
          {error && <div className="qpart-page-error" role="alert">{error}</div>}
          {single && <><ResultTable rows={[single]} /><Details r={single} /></>}
          {compare && <><ResultTable rows={compare.results} best={compare.recommended_strategy} />{compare.results.filter((r) => r.status !== "failed").map((r) => <Details key={r.strategy} r={r} />)}</>}
        </>
      )}
    </section>
  );
}
