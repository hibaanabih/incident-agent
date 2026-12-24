"""Tests the loop with a fake model, so the tests are free and work offline."""

from types import SimpleNamespace as Fake

import pytest

from incident_agent.agent import MAX_STEPS, Agent, AgentError
from incident_agent.simulator import create_incident

INCIDENT = create_incident(1, "memory_leak")
ANSWER = {"cause": "memory_leak", "confidence": "high", "evidence": ["Code 137"], "next_step": "Restart"}


def tool_call(name, arguments, call_id="call_1"):
    return Fake(type="tool_use", id=call_id, name=name, input=arguments)


def reply(*blocks, stop_reason="tool_use"):
    return Fake(content=list(blocks), stop_reason=stop_reason, usage=Fake(input_tokens=10, output_tokens=5))


class FakeClient:
    """Plays back prepared replies and remembers what it was sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.messages = self

    def create(self, **request):
        self.requests.append(list(request["messages"]))
        return self.replies.pop(0)


def test_uses_a_tool_and_then_answers():
    client = FakeClient(
        reply(tool_call("get_logs", {"level": "ERROR"}, "a"), tool_call("get_metrics", {"name": "memory_percent"}, "b")),
        reply(tool_call("submit_diagnosis", ANSWER)),
    )
    agent = Agent(client, "fake-model")

    assert agent.investigate(INCIDENT).cause == "memory_leak"
    results = client.requests[1][-1]["content"]
    assert [result["tool_use_id"] for result in results] == ["a", "b"]
    assert "137" in results[0]["content"]
    assert (agent.input_tokens, agent.output_tokens) == (20, 10)


@pytest.mark.parametrize(
    "bad_call",
    [
        tool_call("get_metrics", {"name": "happiness"}),
        tool_call("get_metrics", {}),
        tool_call("submit_diagnosis", {"cause": "ghosts"}),
    ],
)
def test_tells_the_model_about_mistakes(bad_call):
    client = FakeClient(reply(bad_call), reply(tool_call("submit_diagnosis", ANSWER)))
    assert Agent(client, "fake-model").investigate(INCIDENT).cause == "memory_leak"
    assert client.requests[1][-1]["content"][0]["is_error"] is True


def test_reminds_the_model_to_submit():
    client = FakeClient(reply(Fake(type="text", text="Done"), stop_reason="end_turn"), reply(tool_call("submit_diagnosis", ANSWER)))
    assert Agent(client, "fake-model").investigate(INCIDENT).cause == "memory_leak"


def test_stops_instead_of_looping_forever():
    client = FakeClient(*[reply(tool_call("get_logs", {})) for _ in range(MAX_STEPS)])
    with pytest.raises(AgentError, match="No diagnosis"):
        Agent(client, "fake-model").investigate(INCIDENT)


def test_stops_when_the_model_is_cut_off():
    with pytest.raises(AgentError, match="max_tokens"):
        Agent(FakeClient(reply(stop_reason="max_tokens")), "fake-model").investigate(INCIDENT)
