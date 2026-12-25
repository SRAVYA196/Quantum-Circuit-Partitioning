"""Executable gate-cut and wire-cut circuit knitting (qiskit-addon-cutting).

Unlike ``gate_cut.py`` / ``wire_cut.py`` (structural planning metadata), this
module really cuts the circuit, samples the subcircuit experiments on the Aer
simulator and reconstructs expectation values of Pauli observables.
"""

from __future__ import annotations

import time
import warnings

import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit_addon_cutting import (
    cut_wires,
    expand_observables,
    generate_cutting_experiments,
    partition_problem,
    reconstruct_expectation_values,
)
from qiskit_addon_cutting.automated_cut_finding import (
    DeviceConstraints,
    OptimizationParameters,
    find_cuts,
)
from qiskit_aer.primitives import SamplerV2

from app.quantum.circuit_validator import validate_circuit

STRATEGIES = {
    "gate": {"gate_lo": True, "wire_lo": False},
    "wire": {"gate_lo": False, "wire_lo": True},
    "hybrid": {"gate_lo": True, "wire_lo": True},
}
MAX_EXACT_QUBITS = 20


def default_observables(num_qubits: int) -> SparsePauliOp:
    """Z on every qubit plus ZZ on neighbouring qubit pairs."""
    labels = []
    for i in range(num_qubits):
        s = ["I"] * num_qubits
        s[num_qubits - 1 - i] = "Z"
        labels.append("".join(s))
    for i in range(num_qubits - 1):
        s = ["I"] * num_qubits
        s[num_qubits - 1 - i] = "Z"
        s[num_qubits - 2 - i] = "Z"
        labels.append("".join(s))
    return SparsePauliOp(labels)


def _prepare(circuit: QuantumCircuit) -> QuantumCircuit:
    validate_circuit(circuit)
    work = circuit.remove_final_measurements(inplace=False)
    work = work.decompose() if any(
        i.operation.num_qubits > 2 for i in work.data
    ) else work
    return work


def plan_cuts(circuit: QuantumCircuit, max_qubits: int, strategy: str, seed: int = 111):
    """Find cuts with the automated optimiser; return (cut circuit, info)."""
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {sorted(STRATEGIES)}.")
    if not 1 <= max_qubits < circuit.num_qubits:
        raise ValueError("max_qubits must be at least 1 and below the circuit width.")
    params = OptimizationParameters(seed=seed, **STRATEGIES[strategy])
    cut_circuit, meta = find_cuts(
        circuit, params, DeviceConstraints(qubits_per_subcircuit=max_qubits)
    )
    cuts = meta["cuts"]
    gate_cuts = [c for c in cuts if c[0] == "Gate Cut"]
    wire_cuts = [c for c in cuts if c[0] == "Wire Cut"]
    info = {
        "strategy": strategy,
        "gate_cuts": len(gate_cuts),
        "wire_cuts": len(wire_cuts),
        "total_cuts": len(cuts),
        "sampling_overhead": float(meta["sampling_overhead"]),
        "cuts": [{"type": c[0], "location": str(c[1])} for c in cuts],
    }
    return cut_circuit, info


def run_cutting(
    circuit: QuantumCircuit,
    *,
    max_qubits: int,
    strategy: str = "gate",
    shots: int = 1024,
    num_samples: int = 200,
    observables: SparsePauliOp | None = None,
    seed: int = 111,
) -> dict:
    """Cut, execute subcircuit experiments and reconstruct expectations."""
    work = _prepare(circuit)
    n = work.num_qubits
    obs = observables or default_observables(n)

    start = time.perf_counter()
    cut_circuit, info = plan_cuts(work, max_qubits, strategy, seed)
    if info["wire_cuts"]:
        cut_circuit = cut_wires(cut_circuit)
        sub_obs = expand_observables(obs.paulis, work, cut_circuit)
    else:
        sub_obs = obs.paulis
    problem = partition_problem(cut_circuit, observables=sub_obs)
    subcircuits, subobservables = problem.subcircuits, problem.subobservables

    experiments, coefficients = generate_cutting_experiments(
        subcircuits, subobservables, num_samples=num_samples
    )
    sampler = SamplerV2(seed=seed)
    results = {
        label: sampler.run(batch, shots=shots).result()
        for label, batch in experiments.items()
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        values = np.real(reconstruct_expectation_values(results, coefficients, subobservables))
    elapsed = time.perf_counter() - start

    result = {
        "status": "cut_and_reconstructed",
        **info,
        "num_qubits": n,
        "max_qubits_per_subcircuit": max(s.num_qubits for s in subcircuits.values()),
        "subcircuit_count": len(subcircuits),
        "subcircuit_qubits": {str(k): v.num_qubits for k, v in subcircuits.items()},
        "experiment_circuits": int(sum(len(v) for v in experiments.values())),
        "shots": shots,
        "num_samples": num_samples,
        "runtime_seconds": elapsed,
        "observables": [str(p) for p in obs.paulis],
        "reconstructed": [float(v) for v in values],
    }
    if n <= MAX_EXACT_QUBITS:
        state = Statevector(work)
        exact = [float(np.real(state.expectation_value(p))) for p in obs.paulis]
        errs = np.abs(np.array(result["reconstructed"]) - np.array(exact))
        result.update(
            exact=exact,
            mean_abs_error=float(errs.mean()),
            max_abs_error=float(errs.max()),
            fidelity=float(max(0.0, 1.0 - errs.mean())),
        )
    return result


def compare_strategies(circuit: QuantumCircuit, *, max_qubits: int, **kw) -> dict:
    """Run gate, wire and hybrid cutting and report the cheapest."""
    rows, best = [], None
    for strategy in STRATEGIES:
        try:
            row = run_cutting(circuit, max_qubits=max_qubits, strategy=strategy, **kw)
        except Exception as exc:  # strategy may be infeasible for this limit
            row = {"strategy": strategy, "status": "failed", "error": str(exc)[:200]}
        rows.append(row)
        if row.get("status") == "cut_and_reconstructed" and (
            best is None or row["sampling_overhead"] < best["sampling_overhead"]
        ):
            best = row
    return {
        "status": "completed",
        "results": rows,
        "recommended_strategy": best["strategy"] if best else None,
    }
