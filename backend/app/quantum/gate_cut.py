"""Metadata-based gate-cut support for structural partition planning."""

from __future__ import annotations

from qiskit import QuantumCircuit

from app.quantum.circuit_validator import validate_circuit


def identify_gate_cut_candidates(
    circuit: QuantumCircuit,
    *,
    operation_names: set[str] | None = None,
) -> list[dict]:
    """Return all two-qubit interactions that can be treated as gate cuts."""
    validate_circuit(circuit)
    allowed = operation_names or {"cx", "cz", "swap", "crx", "cry", "crz"}
    candidates: list[dict] = []

    for operation_index, instruction in enumerate(circuit.data):
        operation = instruction.operation
        if operation.num_qubits != 2:
            continue
        if instruction.operation.name not in allowed:
            continue

        qubit_indices = [
            circuit.find_bit(qubit).index for qubit in instruction.qubits
        ]
        cost = {
            "cx": 1.0,
            "cz": 1.1,
            "swap": 1.4,
            "crx": 1.3,
            "cry": 1.3,
            "crz": 1.3,
        }.get(operation.name, 1.2)

        candidates.append(
            {
                "operation_index": operation_index,
                "operation_name": operation.name,
                "qubits": sorted(qubit_indices),
                "candidate_cut_type": "gate_cut",
                "estimated_runtime_cost": cost,
                "estimated_sampling_overhead": cost * 2.0,
                "cut_cost": cost,
            }
        )
    return candidates


def cut_gates(
    circuit: QuantumCircuit,
    operation_indices: list[int] | None = None,
    *,
    mode: str = "structural",
) -> dict:
    """Return a structural gate-cut plan instead of exact executable cuts."""
    candidates = identify_gate_cut_candidates(circuit)
    selected = candidates
    if operation_indices is not None:
        selected = [
            candidate
            for candidate in candidates
            if candidate["operation_index"] in set(operation_indices)
        ]

    return {
        "status": "gate_cut_plan",
        "mode": mode,
        "cut_count": len(selected),
        "candidate_cut_count": len(candidates),
        "operation_indices": [item["operation_index"] for item in selected],
        "cuts": selected,
        "scope": (
            "Structural gate-cut metadata for the partition planner. This is "
            "not an exact quantum circuit-knitting execution of a cut gate."
        ),
    }
