import pytest

from incident_agent.simulator import CAUSES, MAX_DB_CONNECTIONS, create_incident


def test_same_seed_gives_same_incident():
    assert create_incident(7) == create_incident(7)


@pytest.mark.parametrize("cause", CAUSES)
@pytest.mark.parametrize("seed", range(30))
def test_data_is_complete_and_does_not_reveal_the_answer(seed, cause):
    incident = create_incident(seed, cause)
    assert incident.cause == cause
    assert all(len(values) == 60 for values in incident.metrics.values())
    visible = incident.alert + str(incident.logs)
    assert not any(name in visible for name in CAUSES)


@pytest.mark.parametrize("seed", range(30))
def test_each_cause_leaves_its_own_signs(seed):
    pool = create_incident(seed, "db_pool_exhausted").metrics
    leak = create_incident(seed, "memory_leak").metrics
    deploy = create_incident(seed, "bad_deploy").metrics
    assert max(pool["db_connections"]) == MAX_DB_CONNECTIONS
    assert max(leak["memory_percent"]) > 95
    assert max(deploy["memory_percent"]) < 50 and max(deploy["db_connections"]) < 10
    assert max(deploy["error_rate_percent"]) > 20
