const API_URL = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

async function post(path, body) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Could not reach the backend. Start the FastAPI server first.");
  }
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(payload.detail)
      ? payload.detail.map((d) => d.msg).join("; ")
      : payload.detail;
    throw new Error(detail || `Request failed (${response.status}).`);
  }
  return payload;
}

const toBody = (qasm, o) => ({
  qasm,
  max_qubits_per_subcircuit: Number(o.maxQubits),
  strategy: o.strategy,
  shots: Number(o.shots),
  num_samples: Number(o.numSamples),
});

export const runCutting = (qasm, o) => post("/api/cutting/run", toBody(qasm, o));
export const compareCutting = (qasm, o) => post("/api/cutting/compare", toBody(qasm, o));
