"""A simple rule-based investigator, without AI.

It follows a common shortcut: blame the last deploy. We compare the agent with
it, because an AI agent is only worth using if it beats a few lines of code.
"""

from .diagnosis import Diagnosis
from .simulator import Incident


def investigate(incident: Incident) -> Diagnosis:
    messages = " ".join(entry["message"] for entry in incident.logs).lower()

    if "deploy finished" in messages:
        return Diagnosis("bad_deploy", "low", ["There was a deploy in the last hour"], "Roll back the last deploy")
    if "code 137" in messages:
        return Diagnosis("memory_leak", "low", ["The process exited with code 137"], "Restart the service")
    return Diagnosis("db_pool_exhausted", "low", ["No deploy and no crash in the logs"], "Check database connections")
