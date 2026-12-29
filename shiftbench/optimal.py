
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
    """Minimise total carbon-weighted energy while meeting all jobs.

    Returns:
        allocation: {(job_id, hour): kWh}
        unmet: {job_id: kWh not delivered}

    Raises:
        ValueError: If inputs are invalid or no feasible schedule exists.
    """

    # Validate jobs.
    if not isinstance(jobs, list):
        raise ValueError("jobs must be a list")

    if not all(isinstance(job, Job) for job in jobs):
        raise ValueError("Every item in jobs must be a Job")

    if len({job.job_id for job in jobs}) != len(jobs):
        raise ValueError("job_id values must be unique")

    # Validate site capacity.
    if (
        isinstance(capacity_kwh, bool)
        or not isinstance(capacity_kwh, (int, float))
        or not math.isfinite(capacity_kwh)
        or capacity_kwh <= 0
    ):
        raise ValueError("capacity_kwh must be finite and positive")

    # Validate carbon intensity data.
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

    # An empty workload has an empty valid schedule.
    if not jobs:
        allocation = {}
        unmet = {}
        validate_schedule(jobs, allocation, unmet, capacity_kwh)
        return allocation, unmet

    # Create one LP variable for each job-hour combination.
    variables = [
        (job, t)
        for job in jobs
        for t in range(job.arrival, job.deadline)
    ]

    objective = np.array(
        [carbon_intensity[t] for job, t in variables],
        dtype=float,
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

    # Total allocation in each hour cannot exceed site capacity.
    A_ub = []
    b_ub = []

    for t in range(horizon):
        A_ub.append([
            1.0 if variable_t == t else 0.0
            for variable_job, variable_t in variables
        ])
        b_ub.append(capacity_kwh)

    # Each job's hourly allocation cannot exceed its maximum power.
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

    # The LP benchmark requires a complete feasible schedule.
    if not result.success:
        raise ValueError(
            f"No feasible schedule found: {result.message}"
        )

    allocation = {}

    for (job, t), amount in zip(variables, result.x):
        if amount > 1e-9:
            allocation[(job.job_id, t)] = float(amount)

    unmet = {job.job_id: 0.0 for job in jobs}

    # Independently verify the LP's returned schedule.
    validate_schedule(jobs, allocation, unmet, capacity_kwh)

    return allocation, unmet
