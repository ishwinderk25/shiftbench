
"""Exact linear-programming benchmark for ShiftBench."""

import math
from collections.abc import Sequence

import numpy as np
from scipy.optimize import linprog

from shiftbench.jobs import Job
from shiftbench.validation import validate_schedule


def optimal(
    jobs: list[Job],
    carbon_intensity: Sequence[float],
    capacity_kwh: float,
) -> tuple[dict[tuple[str, int], float], dict[str, float]]:
    """Minimise total carbon-weighted energy while meeting all jobs."""

    if not isinstance(jobs, list):
        raise ValueError("jobs must be a list")

    if not all(isinstance(job, Job) for job in jobs):
        raise ValueError("Every item in jobs must be a Job")

    if len({job.job_id for job in jobs}) != len(jobs):
        raise ValueError("job_id values must be unique")

    if (
        isinstance(capacity_kwh, bool)
        or not isinstance(capacity_kwh, (int, float))
        or not math.isfinite(capacity_kwh)
        or capacity_kwh <= 0
    ):
        raise ValueError("capacity_kwh must be finite and positive")

    if not isinstance(carbon_intensity, Sequence):
        raise ValueError("carbon_intensity must be a sequence")

    if isinstance(carbon_intensity, (str, bytes)):
        raise ValueError("carbon_intensity must contain numeric values")

    horizon = max((job.deadline for job in jobs), default=0)

    if len(carbon_intensity) < horizon:
        raise ValueError(
            "carbon_intensity must cover every hour up to the last deadline"
        )

    if not all(
        not isinstance(c, bool)
        and isinstance(c, (int, float))
        and math.isfinite(c)
        and c >= 0
        for c in carbon_intensity
    ):
        raise ValueError(
            "carbon intensities must be finite and non-negative"
        )

    if not jobs:
        allocation = {}
        unmet = {}
        validate_schedule(jobs, allocation, unmet, capacity_kwh)
        return allocation, unmet

    variables = [
        (job, t)
        for job in jobs
        for t in range(job.arrival, job.deadline)
    ]

    objective = np.array(
        [carbon_intensity[t] for job, t in variables],
        dtype=float,
    )

    A_eq = []
    b_eq = []

    for job in jobs:
        A_eq.append([
            1.0 if variable_job.job_id == job.job_id else 0.0
            for variable_job, t in variables
        ])
        b_eq.append(job.energy_kwh)

    A_ub = []
    b_ub = []

    for t in range(horizon):
        A_ub.append([
            1.0 if variable_t == t else 0.0
            for variable_job, variable_t in variables
        ])
        b_ub.append(capacity_kwh)

    bounds = [
        (0, job.max_power_kw)
        for job, t in variables
    ]

    result = linprog(
        objective,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(A_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs",
    )

    if not result.success:
        raise ValueError(
            f"No feasible schedule found: {result.message}"
        )

    allocation = {}

    for (job, t), amount in zip(variables, result.x):
        if amount > 1e-9:
            allocation[(job.job_id, t)] = float(amount)

    unmet = {job.job_id: 0.0 for job in jobs}

    validate_schedule(jobs, allocation, unmet, capacity_kwh)

    return allocation, unmet


def optimal_wet_bulb_exposure_range(
    jobs: list[Job],
    carbon_intensity: Sequence[float],
    wet_bulb: Sequence[float],
    capacity_kwh: float,
) -> tuple[float, float]:
    """Find the wet-bulb exposure range among carbon-optimal schedules.

    Returns:
        (minimum_exposure, maximum_exposure)

    Exposure is measured in degrees Celsius multiplied by kWh.
    These values are stylised proxies, not actual water consumption.
    """

    if not isinstance(wet_bulb, Sequence):
        raise ValueError("wet_bulb must be a sequence")

    if isinstance(wet_bulb, (str, bytes)):
        raise ValueError("wet_bulb must contain numeric values")

    if not all(
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        for value in wet_bulb
    ):
        raise ValueError("Wet-bulb values must be finite numbers")

    # First find the minimum achievable carbon objective.
    carbon_allocation, _ = optimal(
        jobs,
        carbon_intensity,
        capacity_kwh,
    )

    if not jobs:
        return 0.0, 0.0

    horizon = max(job.deadline for job in jobs)

    if len(wet_bulb) < horizon:
        raise ValueError(
            "wet_bulb must cover every hour up to the last deadline"
        )

    variables = [
        (job, t)
        for job in jobs
        for t in range(job.arrival, job.deadline)
    ]

    carbon_objective = np.array(
        [carbon_intensity[t] for job, t in variables],
        dtype=float,
    )

    wet_bulb_objective = np.array(
        [wet_bulb[t] for job, t in variables],
        dtype=float,
    )

    # Calculate the carbon objective of the optimal schedule.
    carbon_optimum = sum(
        amount * carbon_intensity[hour]
        for (_, hour), amount in carbon_allocation.items()
    )

    # Each job must receive its full energy requirement.
    A_eq = []
    b_eq = []

    for job in jobs:
        A_eq.append([
            1.0 if variable_job.job_id == job.job_id else 0.0
            for variable_job, t in variables
        ])
        b_eq.append(job.energy_kwh)

    # Keep the carbon objective at its optimal value.
    A_eq.append(carbon_objective.tolist())
    b_eq.append(carbon_optimum)

    # Respect site capacity in every hour.
    A_ub = []
    b_ub = []

    for t in range(horizon):
        A_ub.append([
            1.0 if variable_t == t else 0.0
            for variable_job, variable_t in variables
        ])
        b_ub.append(capacity_kwh)

    bounds = [
        (0, job.max_power_kw)
        for job, t in variables
    ]

    # Find the lowest wet-bulb exposure among carbon-optimal schedules.
    minimum_result = linprog(
        wet_bulb_objective,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(A_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs",
    )

    if not minimum_result.success:
        raise ValueError(
            "Could not find minimum wet-bulb exposure: "
            f"{minimum_result.message}"
        )

    # Find the highest wet-bulb exposure among carbon-optimal schedules.
    maximum_result = linprog(
        -wet_bulb_objective,
        A_ub=np.array(A_ub),
        b_ub=np.array(b_ub),
        A_eq=np.array(A_eq),
        b_eq=np.array(b_eq),
        bounds=bounds,
        method="highs",
    )

    if not maximum_result.success:
        raise ValueError(
            "Could not find maximum wet-bulb exposure: "
            f"{maximum_result.message}"
        )

    minimum_exposure = float(minimum_result.fun)
    maximum_exposure = float(-maximum_result.fun)

    return minimum_exposure, maximum_exposure
