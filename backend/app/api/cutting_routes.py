"""Routes for executable gate-cut / wire-cut circuit knitting."""

from fastapi import APIRouter, HTTPException

from app.quantum.circuit_cutting import compare_strategies, run_cutting
from app.quantum.circuit_parser import parse_openqasm
from app.schemas.cutting_schema import CuttingRequest

router = APIRouter(prefix="/api/cutting", tags=["cutting"])


def _parse(request: CuttingRequest):
    try:
        return parse_openqasm(request.qasm)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/run")
def run(request: CuttingRequest) -> dict:
    """Cut with the chosen strategy, run subcircuits and reconstruct."""
    circuit = _parse(request)
    try:
        return run_cutting(
            circuit,
            max_qubits=request.max_qubits_per_subcircuit,
            strategy=request.strategy,
            shots=request.shots,
            num_samples=request.num_samples,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Cutting failed: {exc}") from exc


@router.post("/compare")
def compare(request: CuttingRequest) -> dict:
    """Run gate, wire and hybrid cutting and compare them."""
    circuit = _parse(request)
    try:
        return compare_strategies(
            circuit,
            max_qubits=request.max_qubits_per_subcircuit,
            shots=request.shots,
            num_samples=request.num_samples,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
