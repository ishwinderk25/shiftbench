
from experiments.run_all import run_experiment


def test_experiment_runs_all_four_policies():
    results = run_experiment()

    assert set(results) == {
        "FIFO",
        "Greedy",
        "Threshold",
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
