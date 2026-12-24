import pytest

from incident_agent.simulator import create_incident
from incident_agent.tools import get_logs, get_metrics, run_tool, search_runbook

INCIDENT = create_incident(1, "memory_leak")


def test_logs_can_be_filtered():
    result = get_logs(INCIDENT, level="ERROR", contains="CODE 137")
    assert "exited with code 137" in result
    assert "INFO" not in result


def test_logs_without_matches():
    assert get_logs(INCIDENT, contains="dragons") == "No log lines matched."


def test_metrics_are_sampled():
    assert get_metrics(INCIDENT, "memory_percent").count(":") == 40  # 20 clock times and 20 separators


def test_runbook_search_finds_the_right_page():
    assert search_runbook("memory restart 137").startswith("# Memory leak")
    assert search_runbook("dragons").startswith("No runbook")


def test_wrong_input_gives_an_error():
    with pytest.raises(ValueError):
        get_metrics(INCIDENT, "happiness")
    with pytest.raises(ValueError):
        run_tool(INCIDENT, "delete_everything", {})
