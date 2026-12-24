"""The tools the agent can use, and the descriptions the model reads.

The model cannot run code by itself. It can only ask us to run one of these
tools. We decide what happens, and we send the result back.
"""

import json
from pathlib import Path

from .simulator import CAUSES, Incident, clock

RUNBOOK_DIR = Path(__file__).parent.parent / "runbooks"
MAX_LOG_LINES = 40
LEVELS = ("INFO", "WARN", "ERROR")
METRICS = ("error_rate_percent", "latency_ms", "db_connections", "memory_percent")

TOOL_DEFINITIONS = [
    {
        "name": "get_logs",
        "description": "Get log lines from bookstore-api for the last hour, newest last. Returns at most 40 lines, so filter by level or text.",
        "input_schema": {
            "type": "object",
            "properties": {
                "level": {"type": "string", "enum": list(LEVELS), "description": "Only show this level"},
                "contains": {"type": "string", "description": "Only show lines that contain this text"},
            },
        },
    },
    {
        "name": "get_metrics",
        "description": "Get one metric for the last hour, sampled every third minute.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "enum": list(METRICS)}},
            "required": ["name"],
        },
    },
    {
        "name": "search_runbook",
        "description": "Search the runbooks for known problems, their signs and the recommended next step.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Keywords, for example: memory restart"}},
            "required": ["query"],
        },
    },
    {
        "name": "submit_diagnosis",
        "description": "Submit the final diagnosis. Call this once, when the evidence supports one cause.",
        "input_schema": {
            "type": "object",
            "properties": {
                "cause": {"type": "string", "enum": list(CAUSES)},
                "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
                "evidence": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Two to four short facts from the logs and metrics",
                },
                "next_step": {"type": "string", "description": "What a human should do now"},
            },
            "required": ["cause", "confidence", "evidence", "next_step"],
        },
    },
]


def get_logs(incident: Incident, level: str | None = None, contains: str | None = None) -> str:
    if level is not None and level not in LEVELS:
        raise ValueError(f"level must be one of {', '.join(LEVELS)}")
    lines = [
        f"{entry['time']} {entry['level']} {entry['message']}"
        for entry in incident.logs
        if (level is None or entry["level"] == level)
        and (contains is None or contains.lower() in entry["message"].lower())
    ]
    if not lines:
        return "No log lines matched."
    shown = lines[-MAX_LOG_LINES:]
    header = f"Showing {len(shown)} of {len(lines)} matching lines."
    return "\n".join([header, *shown])


def get_metrics(incident: Incident, name: str) -> str:
    if name not in incident.metrics:
        raise ValueError(f"name must be one of {', '.join(METRICS)}")
    values = incident.metrics[name]
    return json.dumps({clock(minute): values[minute] for minute in range(0, len(values), 3)})


def search_runbook(query: str) -> str:
    """Return the two runbooks that share the most words with the query."""
    words = [word for word in query.lower().split() if len(word) > 2]
    matches = []
    for path in sorted(RUNBOOK_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        score = sum(word in text.lower() for word in words)
        if score:
            matches.append((score, text))
    if not matches:
        return "No runbook matched. Try other keywords."
    matches.sort(key=lambda match: match[0], reverse=True)
    return "\n\n---\n\n".join(text for _, text in matches[:2])


def run_tool(incident: Incident, name: str, arguments: dict) -> str:
    """Run the tool the model asked for."""
    if name == "get_logs":
        return get_logs(incident, **arguments)
    if name == "get_metrics":
        return get_metrics(incident, **arguments)
    if name == "search_runbook":
        return search_runbook(**arguments)
    raise ValueError(f"Unknown tool: {name}")
