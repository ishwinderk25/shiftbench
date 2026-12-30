
"""Run a reproducible synthetic ShiftBench experiment."""

import math
import random
from collections.abc import Sequence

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
    """Generate reproducible forecasts with increasing lead-time error.

    The current hour is assumed to be known exactly.
    Forecast uncertainty increases with the number of hours ahead.

    Forecasts are full-horizon rows so they can be passed directly
    to the rolling-horizon scheduling policy.
    """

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


def run_experiment():
    """Run all scheduling policies on the same synthetic workload."""

    # Synthetic workload: three deferrable batch jobs.
    jobs = [
        Job("A", arrival=0, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("B", arrival=1, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("C", arrival=0, deadline=3, energy_kwh=2, max_power_kw=1),
    ]

    # Actual synthetic hourly signals.
    carbon_intensity = [300, 100, 250, 80]
    wet_bulb = [20, 22, 24, 26]

    capacity_kwh = 2
    threshold_gco2 = 150

    # Generate forecasts available to the rolling-horizon policy.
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

        # Evaluate every policy using actual signals, not forecasts.
        results[policy_name] = calculate_metrics(
            allocation,
            unmet,
            carbon_intensity,
            wet_bulb,
        )

    return results


if __name__ == "__main__":
    experiment_results = run_experiment()

    print("ShiftBench synthetic experiment")
    print("=" * 55)

    for policy_name, metrics in experiment_results.items():
        print(f"\n{policy_name}")

        for metric_name, value in metrics.items():
            if value is None:
                print(f"  {metric_name}: N/A")
            else:
                print(f"  {metric_name}: {value:.2f}")
