
from experiments.run_all import (
    generate_carbon_forecasts,
    run_experiment,
)


def test_experiment_runs_all_five_policies():
    results = run_experiment()

    assert set(results) == {
        "FIFO",
        "Greedy",
        "Threshold",
        "Rolling Horizon",
        "LP",
    }


def test_experiment_returns_all_five_metrics():
    results = run_experiment()

    expected_metrics = {
        "total_energy_kwh",
        "total_carbon_gco2",
        "wet_bulb_weighted_energy_c_kwh",
        "energy_weighted_mean_wet_bulb_c",
        "unmet_energy_kwh",
    }

    for policy_results in results.values():
        assert set(policy_results) == expected_metrics


def test_lp_meets_all_job_energy():
    results = run_experiment()

    assert results["LP"]["unmet_energy_kwh"] < 1e-9


def test_experiment_is_reproducible():
    first_run = run_experiment()
    second_run = run_experiment()

    assert first_run == second_run


def test_forecast_generation_is_reproducible():
    actual = [300, 100, 250, 80]

    first = generate_carbon_forecasts(actual, seed=42)
    second = generate_carbon_forecasts(actual, seed=42)

    assert first == second


def test_forecasts_know_the_current_hour():
    actual = [300, 100, 250, 80]

    forecasts = generate_carbon_forecasts(actual, seed=42)

    for hour in range(len(actual)):
        assert forecasts[hour][hour] == actual[hour]


def test_forecasts_have_non_negative_values():
    actual = [300, 100, 250, 80]

    forecasts = generate_carbon_forecasts(actual, seed=42)

    for forecast in forecasts:
        assert all(value >= 0 for value in forecast)


def test_forecasts_cover_the_complete_horizon():
    actual = [300, 100, 250, 80]

    forecasts = generate_carbon_forecasts(actual, seed=42)

    assert len(forecasts) == len(actual)

    for forecast in forecasts:
        assert len(forecast) == len(actual)
