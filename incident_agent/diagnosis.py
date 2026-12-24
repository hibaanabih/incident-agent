"""The answer format that both the agent and the baseline use."""

from dataclasses import dataclass

from .simulator import CAUSES


@dataclass
class Diagnosis:
    cause: str
    confidence: str
    evidence: list[str]
    next_step: str

    @classmethod
    def from_model(cls, data: dict) -> "Diagnosis":
        """Check the model's answer before we trust it."""
        missing = {"cause", "confidence", "evidence", "next_step"} - data.keys()
        if missing:
            raise ValueError(f"Missing fields: {', '.join(sorted(missing))}")
        if data["cause"] not in CAUSES:
            raise ValueError(f"cause must be one of {', '.join(CAUSES)}")
        if data["confidence"] not in ("low", "medium", "high"):
            raise ValueError("confidence must be low, medium or high")
        if not isinstance(data["evidence"], list) or not data["evidence"]:
            raise ValueError("evidence must be a list with at least one fact")
        return cls(data["cause"], data["confidence"], [str(item) for item in data["evidence"]], str(data["next_step"]))
