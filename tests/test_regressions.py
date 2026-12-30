
from shiftbench.jobs import Job
from shiftbench.policies import rolling_horizon


def test_rolling_horizon_handles_tight_deadline():
    job = Job(
        "a",
        0,
        7,
        energy_kwh=2.1,
        max_power_kw=0.3,
    )

    _, unmet = rolling_horizon(
        [job],
        [[1.0] * 7] * 7,
        0.3,
    )

    assert unmet["a"] == 0.0
