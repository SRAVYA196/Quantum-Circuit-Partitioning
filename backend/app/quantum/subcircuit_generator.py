"""Generate subcircuits from a structural partition plan."""

from __future__ import annotations

from qiskit import QuantumCircuit

from app.quantum.circuit_validator import validate_circuit


def generate_subcircuits(
    circuit: QuantumCircuit,
    partition_plan: dict,
) -> list[dict]:
    """Create one circuit per partition and return metadata with each circuit."""
    validate_circuit(circuit)
    partitions = partition_plan.get("partitions")
    if not isinstance(partitions, list) or not partitions:
        raise ValueError("Partition plan must include at least one partition.")

    subcircuits: list[dict] = []
    for partition in partitions:
        qubits = partition.get("qubits", [])
        if not qubits:
            continue

        mapping = {old_qubit: new_index for new_index, old_qubit in enumerate(qubits)}
        subcircuit = QuantumCircuit(len(qubits))

        for instruction in circuit.data:
            qargs = [
                circuit.find_bit(qubit).index for qubit in instruction.qubits
            ]
            if all(qubit in mapping for qubit in qargs):
                mapped_qubits = [mapping[qubit] for qubit in qargs]
                if instruction.operation.name == "measure":
                    subcircuit.measure(mapped_qubits, list(range(len(mapped_qubits))))
                else:
                    subcircuit.append(
                        instruction.operation,
                        mapped_qubits,
                    )

        subcircuits.append(
            {
                "partition_id": partition.get("partition_id", len(subcircuits)),
                "qubits": qubits,
                "qubit_count": len(qubits),
                "circuit": subcircuit,
            }
        )

    return subcircuits
