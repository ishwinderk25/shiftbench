
"""Scheduling policies for ShiftBench.

Hourly convention:
Hour t covers [t, t + 1).
A job may run when arrival <= t < deadline.
One hour of execution at P kW delivers P kWh.
"""

import math
from collections.abc import Sequence

from shiftbench.jobs import Job
from shiftbench.validation import validate_schedule

TOLERANCE = 1e-9


def _validate_inputs(
    jobs: list[Job],
    capacity_kwh: float,
) -> None:
    """Validate shared scheduling inputs."""

    if not isinstance(jobs, list):
        raise ValueError("jobs must be a list")

    if (
        isinstance(capacity_kwh, bool)
        or not isinstance(capacity_kwh, (int, float))
        or not math.isfinite(capacity_kwh)
        or capacity_kwh <= 0
    ):
        raise ValueError("capacity_kwh must be finite and positive")

    if not all(isinstance(job, Job) for job in jobs):
        raise ValueError("Every item in jobs must be a Job")

    if len({job.job_id for job in jobs}) != len(jobs):
        raise ValueError("job_id values must be unique")


def fifo(
    jobs: list[Job],
    capacity_kwh: float,
) -> tuple[dict[tuple[str, int], float], dict[str, float]]:
    """Schedule jobs in arrival order."""

    _validate_inputs(jobs, capacity_kwh)

    queue = sorted(jobs, key=lambda j: (j.arrival, j.job_id))
    remaining = {job.job_id: job.energy_kwh for job in queue}
    allocation = {}

    for t in range(max((job.deadline for job in queue), default=0)):
        free = capacity_kwh

        for job in queue:
            if not job.arrival <= t < job.deadline:
                continue

            amount = min(
                remaining[job.job_id],
                job.max_power_kw,
                free,
            )

            if amount > TOLERANCE:
                allocation[(job.job_id, t)] = amount
                remaining[job.job_id] -= amount
                free -= amount

    unmet = {
        job.job_id: (
            remaining[job.job_id]
            if remaining[job.job_id] > TOLERANCE
            else 0.0
        )
        for job in queue
    }

    validate_schedule(jobs, allocation, unmet, capacity_kwh)
    return allocation, unmet


def greedy(
    jobs: list[Job],
    carbon_intensity: Sequence[float],
    capacity_kwh: float,
) -> tuple[dict[tuple[str, int], float], dict[str, float]]:
    """Allocate each job to its cleanest available eligible hours.

    Jobs are processed in (arrival, job_id) order.
    Equal carbon intensities are resolved in favour of earlier hours.

    This is a heuristic, not a globally optimal scheduler.
    """

    _validate_inputs(jobs, capacity_kwh)

    horizon = max((job.deadline for job in jobs), default=0)

    if len(carbon_intensity) < horizon:
        raise ValueError(
            "carbon_intensity must cover every hour up to the last deadline"
        )

    if not all(
        math.isfinite(c) and c >= 0
        for c in carbon_intensity
    ):
        raise ValueError(
            "carbon intensities must be finite and non-negative"
        )

    free = [capacity_kwh] * horizon
    allocation = {}
    unmet = {}

    for job in sorted(jobs, key=lambda j: (j.arrival, j.job_id)):
        remaining = job.energy_kwh

        hours = sorted(
            range(job.arrival, job.deadline),
            key=lambda t: (carbon_intensity[t], t),
        )

        for t in hours:
            amount = min(
                remaining,
                job.max_power_kw,
                free[t],
            )

            if amount > TOLERANCE:
                allocation[(job.job_id, t)] = amount
                free[t] -= amount
                remaining -= amount

        unmet[job.job_id] = (
            remaining if remaining > TOLERANCE else 0.0
        )

    validate_schedule(jobs, allocation, unmet, capacity_kwh)
    return allocation, unmet


def threshold(
    jobs: list[Job],
    carbon_intensity: Sequence[float],
    capacity_kwh: float,
    threshold_gco2: float,
) -> tuple[dict[tuple[str, int], float], dict[str, float]]:
    """Schedule jobs only during hours below the carbon threshold.

    Eligible hours are considered chronologically.
    Jobs are processed in (arrival, job_id) order.
    """

    _validate_inputs(jobs, capacity_kwh)

    if not math.isfinite(threshold_gco2) or threshold_gco2 < 0:
        raise ValueError("threshold_gco2 must be finite and non-negative")

    horizon = max((job.deadline for job in jobs), default=0)

    if len(carbon_intensity) < horizon:
        raise ValueError(
            "carbon_intensity must cover every hour up to the last deadline"
        )

    if not all(
        math.isfinite(c) and c >= 0
        for c in carbon_intensity
    ):
        raise ValueError(
            "carbon intensities must be finite and non-negative"
        )

    free = [capacity_kwh] * horizon
    allocation = {}
    unmet = {}

    for job in sorted(jobs, key=lambda j: (j.arrival, j.job_id)):
        remaining = job.energy_kwh

        for t in range(job.arrival, job.deadline):
            if carbon_intensity[t] > threshold_gco2:
                continue

            amount = min(
                remaining,
                job.max_power_kw,
                free[t],
            )

            if amount > TOLERANCE:
                allocation[(job.job_id, t)] = amount
                free[t] -= amount
                remaining -= amount

            if remaining <= TOLERANCE:
                break

        unmet[job.job_id] = (
            remaining if remaining > TOLERANCE else 0.0
        )

    validate_schedule(jobs, allocation, unmet, capacity_kwh)
    return allocation, unmet
