"""Request schema for executable circuit cutting."""

from pydantic import BaseModel, Field, StrictInt, field_validator

from app.config.settings import settings


class CuttingRequest(BaseModel):
    qasm: str = Field(min_length=1, max_length=settings.max_qasm_characters)
    max_qubits_per_subcircuit: StrictInt = Field(default=3, ge=1, le=settings.max_qubits)
    strategy: str = Field(default="gate", pattern="^(gate|wire|hybrid)$")
    shots: StrictInt = Field(default=1024, ge=1, le=settings.max_shots)
    num_samples: StrictInt = Field(default=200, ge=1, le=5000)

    @field_validator("qasm")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Circuit QASM must not be blank.")
        return v
