
"""Run a reproducible synthetic ShiftBench experiment."""

from shiftbench.jobs import Job
from shiftbench.policies import fifo, greedy, threshold
from shiftbench.optimal import optimal
from shiftbench.metrics import calculate_metrics


def run_experiment():
    """Run all scheduling policies on the same synthetic workload."""

    # Synthetic workload: three deferrable batch jobs.
    jobs = [
        Job("A", arrival=0, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("B", arrival=1, deadline=4, energy_kwh=2, max_power_kw=1),
        Job("C", arrival=0, deadline=3, energy_kwh=2, max_power_kw=1),
    ]

    # Synthetic hourly signals.
    carbon_intensity = [300, 100, 250, 80]
    wet_bulb = [20, 22, 24, 26]

    capacity_kwh = 2
    threshold_gco2 = 150

    policies = {
        "FIFO": lambda: fifo(jobs, capacity_kwh),
        "Greedy": lambda: greedy(
            jobs, carbon_intensity, capacity_kwh
        ),
        "Threshold": lambda: threshold(
            jobs,
            carbon_intensity,
            capacity_kwh,
            threshold_gco2,
        ),
        "LP": lambda: optimal(
            jobs, carbon_intensity, capacity_kwh
        ),
    }

    results = {}

    for policy_name, run_policy in policies.items():
        allocation, unmet = run_policy()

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
            print(f"  {metric_name}: {value:.2f}")
