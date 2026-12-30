from experiments.run_all import create_workload, generate_carbon_forecasts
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
    jobs, carbon, _, capacity = create_workload()

    forecasts = generate_carbon_forecasts(
        carbon,
        seed=172,
        noise_scale=0.5,
    )

    assert rolling_horizon(jobs, forecasts, capacity) == rolling_horizon(
        jobs[::-1],
        forecasts,
        capacity,
    )
