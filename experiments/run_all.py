
"""Run reproducible ShiftBench scheduling and forecast experiments."""

import math
import random
from collections.abc import Sequence
from statistics import mean, stdev

from shiftbench.jobs import Job
from shiftbench.policies import (
    fifo,
    greedy,
    threshold,
    rolling_horizon,
)
from shiftbench.optimal import optimal
from shiftbench.metrics import calculate_metrics


def generate_carbon_forecasts(
    actual_carbon: Sequence[float],
    seed: int = 42,
    noise_scale: float = 0.10,
) -> list[list[float]]:
    """Generate reproducible forecasts with increasing lead-time error."""

    if not isinstance(actual_carbon, Sequence) or isinstance(
        actual_carbon, (str, bytes)
    ):
        raise ValueError("actual_carbon must be a sequence")

    if not actual_carbon:
        raise ValueError("actual_carbon cannot be empty")

    if not all(
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value >= 0
        for value in actual_carbon
    ):
        raise ValueError(
            "Actual carbon values must be finite and non-negative"
        )

    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")

    if (
        isinstance(noise_scale, bool)
        or not isinstance(noise_scale, (int, float))
        or not math.isfinite(noise_scale)
        or noise_scale < 0
    ):
        raise ValueError("noise_scale must be finite and non-negative")

    rng = random.Random(seed)

    horizon = len(actual_carbon)
    forecasts = []

    for current_hour in range(horizon):
        forecast = list(actual_carbon)

        for future_hour in range(current_hour + 1, horizon):
            lead_time = future_hour - current_hour

            relative_error = rng.gauss(
                0,
                noise_scale * lead_time,
            )

            forecast[future_hour] = max(
                0.0,
                actual_carbon[future_hour] * (1 + relative_error),
            )

        forecasts.append(forecast)

    return forecasts


def create_workload():
    """Create the shared synthetic workload and actual signals."""

    jobs = [
        Job("A", arrival=0, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("B", arrival=1, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("C", arrival=0, deadline=3, energy_kwh=2, max_power_kw=1),
    ]

    carbon_intensity = [300, 100, 250, 80]
    wet_bulb = [20, 22, 24, 26]

    capacity_kwh = 2

    return jobs, carbon_intensity, wet_bulb, capacity_kwh


def run_experiment():
    """Run all five scheduling policies on one synthetic workload."""

    jobs, carbon_intensity, wet_bulb, capacity_kwh = create_workload()

    threshold_gco2 = 150

    carbon_forecasts = generate_carbon_forecasts(
        carbon_intensity,
        seed=42,
        noise_scale=0.10,
    )

    policies = {
        "FIFO": lambda: fifo(jobs, capacity_kwh),

        "Greedy": lambda: greedy(
            jobs,
            carbon_intensity,
            capacity_kwh,
        ),

        "Threshold": lambda: threshold(
            jobs,
            carbon_intensity,
            capacity_kwh,
            threshold_gco2,
        ),

        "Rolling Horizon": lambda: rolling_horizon(
            jobs,
            carbon_forecasts,
            capacity_kwh,
        ),

        "LP": lambda: optimal(
            jobs,
            carbon_intensity,
            capacity_kwh,
        ),
    }

    results = {}

    for policy_name, run_policy in policies.items():
        allocation, unmet = run_policy()

        # Evaluate schedules using actual signals, never forecasts.
        results[policy_name] = calculate_metrics(
            allocation,
            unmet,
            carbon_intensity,
            wet_bulb,
        )

    return results


def run_forecast_sensitivity(n_seeds: int = 10):
    """Measure rolling-horizon performance across noise levels and seeds.

    The default sample size is kept small for automated tests.
    The published experiment explicitly requests 5,000 seeds.

    Each run is evaluated using the same actual carbon and wet-bulb
    signals. The LP result is a perfect-information benchmark.

    Carbon standard deviation is the sample standard deviation
    across the selected random seeds.
    """

    if (
        isinstance(n_seeds, bool)
        or not isinstance(n_seeds, int)
        or n_seeds < 2
    ):
        raise ValueError("n_seeds must be an integer of at least 2")

    jobs, carbon_intensity, wet_bulb, capacity_kwh = create_workload()

    noise_levels = [0.00, 0.10, 0.25, 0.50]
    seeds = range(n_seeds)

    lp_allocation, lp_unmet = optimal(
        jobs,
        carbon_intensity,
        capacity_kwh,
    )

    lp_metrics = calculate_metrics(
        lp_allocation,
        lp_unmet,
        carbon_intensity,
        wet_bulb,
    )

    sensitivity_results = {}

    for noise_scale in noise_levels:
        run_metrics = []

        for seed in seeds:
            forecasts = generate_carbon_forecasts(
                carbon_intensity,
                seed=seed,
                noise_scale=noise_scale,
            )

            allocation, unmet = rolling_horizon(
                jobs,
                forecasts,
                capacity_kwh,
            )

            metrics = calculate_metrics(
                allocation,
                unmet,
                carbon_intensity,
                wet_bulb,
            )

            run_metrics.append(metrics)

        carbon_values = [
            run["total_carbon_gco2"]
            for run in run_metrics
        ]

        sensitivity_results[noise_scale] = {
            "mean_carbon_gco2": mean(carbon_values),
            "std_carbon_gco2": stdev(carbon_values),
            "min_carbon_gco2": min(carbon_values),
            "max_carbon_gco2": max(carbon_values),
            "mean_wet_bulb_exposure_c_kwh": mean(
                run["wet_bulb_weighted_energy_c_kwh"]
                for run in run_metrics
            ),
            "mean_unmet_energy_kwh": mean(
                run["unmet_energy_kwh"]
                for run in run_metrics
            ),
            "mean_total_energy_kwh": mean(
                run["total_energy_kwh"]
                for run in run_metrics
            ),
        }

    return lp_metrics, sensitivity_results


def print_metrics(policy_name, metrics):
    """Print a policy's metrics clearly."""

    print(f"\n{policy_name}")

    for metric_name, value in metrics.items():
        if value is None:
            print(f"  {metric_name}: N/A")
        else:
            print(f"  {metric_name}: {value:.2f}")


if __name__ == "__main__":
    experiment_results = run_experiment()

    print("SHIFTBENCH: BASELINE EXPERIMENT")
    print("=" * 60)

    for policy_name, metrics in experiment_results.items():
        print_metrics(policy_name, metrics)

    # The full published sensitivity experiment uses 5,000 seeds.
    n_seeds = 5000

    lp_metrics, sensitivity_results = run_forecast_sensitivity(
        n_seeds=n_seeds
    )

    print("\n\nSHIFTBENCH: FORECAST SENSITIVITY EXPERIMENT")
    print("=" * 60)

    print("\nLP perfect-information benchmark:")
    print(f"  Carbon emissions: {lp_metrics['total_carbon_gco2']:.2f} gCO2")

    print(
        f"  Wet-bulb exposure: "
        f"{lp_metrics['wet_bulb_weighted_energy_c_kwh']:.2f} C*kWh"
    )

    print(
        f"\nRolling Horizon results across {n_seeds:,} seeds "
        "per noise level:"
    )

    print(
        f"{'Noise':<10}"
        f"{'Mean CO2':<12}"
        f"{'Std CO2':<12}"
        f"{'Min CO2':<12}"
        f"{'Max CO2':<12}"
        f"{'Mean WB':<12}"
        f"{'Mean Unmet':<12}"
    )

    for noise_scale, metrics in sensitivity_results.items():
        print(
            f"{noise_scale:<10.2f}"
            f"{metrics['mean_carbon_gco2']:<12.2f}"
            f"{metrics['std_carbon_gco2']:<12.2f}"
            f"{metrics['min_carbon_gco2']:<12.2f}"
            f"{metrics['max_carbon_gco2']:<12.2f}"
            f"{metrics['mean_wet_bulb_exposure_c_kwh']:<12.2f}"
            f"{metrics['mean_unmet_energy_kwh']:<12.2f}"
        )
