"""Writes a first draft of a postmortem."""

from pathlib import Path

from .diagnosis import Diagnosis
from .simulator import Incident

REPORT_DIR = Path("reports")


def write_postmortem(incident: Incident, diagnosis: Diagnosis, approved: bool) -> Path:
    evidence = "\n".join(f"- {fact}" for fact in diagnosis.evidence)
    decision = "Approved by a human" if approved else "Not approved"
    text = f"""# Postmortem draft: incident {incident.seed}

> Draft based on simulated data. A human must check it.

## What happened

{incident.alert}

## Likely cause

{diagnosis.cause} (confidence: {diagnosis.confidence})

## Evidence

{evidence}

## Suggested next step

{diagnosis.next_step}

Decision: {decision}

## To fill in

- Customer impact:
- How we fixed it:
- How we prevent it next time:
"""
    REPORT_DIR.mkdir(exist_ok=True)
    path = REPORT_DIR / f"incident-{incident.seed}.md"
    path.write_text(text, encoding="utf-8")
    return path
