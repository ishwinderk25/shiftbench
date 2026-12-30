
from experiments.run_all import (
    generate_carbon_forecasts,
    run_experiment,
    run_forecast_sensitivity,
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


def test_sensitivity_returns_all_four_noise_levels():
    lp_metrics, sensitivity = run_forecast_sensitivity()

    assert set(sensitivity) == {
        0.00,
        0.10,
        0.25,
        0.50,
    }


def test_sensitivity_returns_all_five_metrics():
    lp_metrics, sensitivity = run_forecast_sensitivity()

    expected_metrics = {
        "total_energy_kwh",
        "total_carbon_gco2",
        "wet_bulb_weighted_energy_c_kwh",
        "energy_weighted_mean_wet_bulb_c",
        "unmet_energy_kwh",
    }

    assert set(lp_metrics) == expected_metrics

    for results in sensitivity.values():
        assert set(results) == expected_metrics


def test_sensitivity_experiment_is_reproducible():
    first_lp, first_sensitivity = run_forecast_sensitivity()
    second_lp, second_sensitivity = run_forecast_sensitivity()

    assert first_lp == second_lp
    assert first_sensitivity == second_sensitivity


def test_all_sensitivity_runs_complete_the_workload():
    lp_metrics, sensitivity = run_forecast_sensitivity()

    assert lp_metrics["unmet_energy_kwh"] < 1e-9

    for results in sensitivity.values():
        assert results["unmet_energy_kwh"] < 1e-9
        assert abs(results["total_energy_kwh"] - 6.0) < 1e-9


def test_perfect_forecasts_match_lp_carbon_benchmark():
    lp_metrics, sensitivity = run_forecast_sensitivity()

    assert abs(
        sensitivity[0.00]["total_carbon_gco2"]
        - lp_metrics["total_carbon_gco2"]
    ) < 1e-6

