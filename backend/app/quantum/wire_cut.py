"""Metadata-based wire-cut support for structural partition planning."""

from __future__ import annotations

from qiskit import QuantumCircuit

from app.quantum.circuit_validator import validate_circuit


def identify_wire_cut_candidates(circuit: QuantumCircuit) -> list[dict]:
    """Return candidate positions where a single-qubit wire can be cut."""
    validate_circuit(circuit)
    candidates: list[dict] = []

    for qubit_index in range(circuit.num_qubits):
        interaction_positions = []
        for operation_index, instruction in enumerate(circuit.data):
            if instruction.operation.num_qubits == 0:
                continue
            if qubit_index in [
                circuit.find_bit(qubit).index for qubit in instruction.qubits
            ]:
                interaction_positions.append(operation_index)

        for position_index, operation_index in enumerate(interaction_positions):
            candidates.append(
                {
                    "qubit": qubit_index,
                    "position_index": position_index,
                    "operation_index": operation_index,
                    "candidate_cut_type": "wire_cut",
                    "estimated_runtime_cost": 1.2,
                    "estimated_sampling_overhead": 1.5,
                    "requires_ancilla": False,
                }
            )

        if interaction_positions:
            candidates.append(
                {
                    "qubit": qubit_index,
                    "position_index": len(interaction_positions),
                    "operation_index": interaction_positions[-1] + 1,
                    "candidate_cut_type": "wire_cut",
                    "estimated_runtime_cost": 1.0,
                    "estimated_sampling_overhead": 1.2,
                    "requires_ancilla": False,
                }
            )
    return candidates


def cut_wires(
    circuit: QuantumCircuit,
    qubit_indices: list[int] | None = None,
    *,
    mode: str = "structural",
) -> dict:
    """Return a structural wire-cut plan instead of a quantum cut circuit."""
    candidates = identify_wire_cut_candidates(circuit)
    selected = candidates
    if qubit_indices is not None:
        selected = [
            candidate
            for candidate in candidates
            if candidate["qubit"] in set(qubit_indices)
        ]

    return {
        "status": "wire_cut_plan",
        "mode": mode,
        "cut_count": len(selected),
        "candidate_cut_count": len(candidates),
        "qubits": [item["qubit"] for item in selected],
        "cuts": selected,
        "scope": (
            "Structural wire-cut metadata for the planner. It identifies one-"
            "qubit boundaries that could be cut, but does not simulate the "
            "full quantum circuit-knitting reconstruction step."
        ),
    }
