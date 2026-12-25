import { CircleHelp, Network } from "lucide-react";
import CuttingGraphView from "../components/cutting/CuttingGraph.jsx";
import CircuitCutting from "../components/cutting/CircuitCutting.jsx";
import CutSummary from "../components/cutting/CutSummary.jsx";

export default function CuttingGraphPage({ qasm = "", onCuttingResult = () => {}, analysis = null, partitionPlan = null, onNavigate = () => {} }) {
  const graph = analysis?.interaction_graph;
  return (
    <main className="qpart-page">
      <header className="qpart-page-heading"><span>STEP 03 · CIRCUIT STRUCTURE</span><h1>Cutting graph</h1><p>Inspect the weighted interaction graph from the analyzed original circuit.</p></header>
      {graph ? <><section className="qpart-analysis-graph"><header><Network size={17} /><div><h2>Analyzed interaction graph</h2><p>{analysis.qubits} qubits · {graph.edges.length} unique interaction pairs</p></div></header><CuttingGraphView interactionGraph={graph} /></section><CutSummary title="Graph summary" summary={{ qubits: analysis.qubits, interaction_pairs: graph.edges.length, structural_plan: partitionPlan ? "available" : "not run" }} /></> : <p className="qpart-page-note">Analyze a circuit first to see its interaction graph.</p>}
      <CircuitCutting qasm={qasm} onResult={onCuttingResult} />
      <p className="qpart-page-note"><CircleHelp size={15} /> The graph shows interactions; use the panel above to run real gate / wire cutting.</p>
      <button type="button" onClick={() => onNavigate("optimization")}>Continue to optimization</button>
    </main>
  );
}
