"""Structural decomposition helpers for circuit partitioning workflows."""

from __future__ import annotations

from qiskit import QuantumCircuit

from app.quantum.circuit_validator import validate_circuit
from app.quantum.subcircuit_generator import generate_subcircuits


def decompose_circuit(
    circuit: QuantumCircuit,
    partition_plan: dict | None = None,
) -> dict:
    """Return structural subcircuits and metadata derived from the circuit."""
    validate_circuit(circuit)
    if partition_plan is None:
        return {
            "status": "decomposed",
            "partition_count": 1,
            "subcircuits": [{
                "partition_id": 0,
                "qubits": list(range(circuit.num_qubits)),
                "qubit_count": circuit.num_qubits,
                "circuit": circuit.copy(),
            }],
        }

    subcircuits = generate_subcircuits(circuit, partition_plan)
    return {
        "status": "structural_decomposition",
        "partition_count": len(subcircuits),
        "subcircuits": subcircuits,
    }
