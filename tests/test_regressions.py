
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


def test_rolling_horizon_is_invariant_to_job_input_order():
    jobs = [
        Job("A", 0, 4, energy_kwh=2, max_power_kw=1),
        Job("B", 1, 4, energy_kwh=2, max_power_kw=1),
        Job("C", 0, 3, energy_kwh=2, max_power_kw=1),
    ]

    reversed_jobs = list(reversed(jobs))

    forecasts = [
        [300, 100, 250, 80],
        [300, 100, 250, 80],
        [300, 100, 250, 80],
        [300, 100, 250, 80],
    ]

    first_allocation, first_unmet = rolling_horizon(
        jobs,
        forecasts,
        2,
    )

    second_allocation, second_unmet = rolling_horizon(
        reversed_jobs,
        forecasts,
        2,
    )

    assert first_allocation == second_allocation
    assert first_unmet == second_unmet
