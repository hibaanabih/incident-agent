"""Measures how often an investigator finds the right cause."""

from collections.abc import Callable

from .agent import AgentError
from .diagnosis import Diagnosis
from .simulator import CAUSES, Incident, create_incident

FIRST_SEED = 1000


def evaluate(investigate: Callable[[Incident], Diagnosis], count: int) -> tuple[int, dict[str, list[int]]]:
    """Run `count` incidents. Returns total correct and [correct, total] for each cause."""
    per_cause = {cause: [0, 0] for cause in CAUSES}
    for number in range(count):
        # Rotate through the causes, so each one is tested about equally often.
        incident = create_incident(FIRST_SEED + number, CAUSES[number % len(CAUSES)])
        try:
            answer = investigate(incident).cause
        except AgentError as error:
            answer = f"no answer ({error})"
        correct = answer == incident.cause
        per_cause[incident.cause][0] += correct
        per_cause[incident.cause][1] += 1
        print(f"{'OK  ' if correct else 'MISS'} incident {incident.seed}: {incident.cause}, answered {answer}")
    return sum(result[0] for result in per_cause.values()), per_cause
