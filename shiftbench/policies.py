
"""Scheduling policies for ShiftBench.

Hourly convention:
Hour t covers [t, t + 1).
A job may run when arrival <= t < deadline.
One hour of execution at P kW delivers P kWh.
"""

import math
from collections.abc import Sequence

from shiftbench.jobs import Job
from shiftbench.optimal import optimal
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


def rolling_horizon(
    jobs: list[Job],
    carbon_forecasts: Sequence[Sequence[float]],
    capacity_kwh: float,
) -> tuple[dict[tuple[str, int], float], dict[str, float]]:
    """Schedule using updated forecasts and repeated LP optimisation.

    At each hour, use the latest forecast to plan over the remaining
    horizon, execute only the current hour, and then replan.
    """

    _validate_inputs(jobs, capacity_kwh)

    if not isinstance(carbon_forecasts, Sequence):
        raise ValueError("carbon_forecasts must be a sequence")

    if isinstance(carbon_forecasts, (str, bytes)):
        raise ValueError("carbon_forecasts must contain forecast rows")

    horizon = max((job.deadline for job in jobs), default=0)

    if len(carbon_forecasts) < horizon:
        raise ValueError(
            "carbon_forecasts must contain one row per decision hour"
        )

    for forecast in carbon_forecasts[:horizon]:
        if not isinstance(forecast, Sequence) or isinstance(
            forecast, (str, bytes)
        ):
            raise ValueError("Each forecast row must be a sequence")

        if len(forecast) < horizon:
            raise ValueError(
                "Each forecast must cover the complete scheduling horizon"
            )

        if not all(
            not isinstance(value, bool)
            and isinstance(value, (int, float))
            and math.isfinite(value)
            and value >= 0
            for value in forecast
        ):
            raise ValueError(
                "Forecast carbon values must be finite and non-negative"
            )

    # Use a deterministic job order whenever the LP is constructed.
    ordered_jobs = sorted(
        jobs,
        key=lambda job: (job.arrival, job.job_id),
    )

    remaining = {
        job.job_id: job.energy_kwh
        for job in ordered_jobs
    }

    allocation = {}

    for current_hour in range(horizon):

        # Include unfinished jobs, including jobs arriving later.
        # Iterate in deterministic order before passing jobs to the LP.
        planning_jobs = []

        for job in ordered_jobs:
            if (
                job.deadline > current_hour
                and remaining[job.job_id] > TOLERANCE
            ):
                planning_jobs.append(
                    Job(
                        job_id=job.job_id,
                        arrival=max(job.arrival, current_hour),
                        deadline=job.deadline,
                        energy_kwh=remaining[job.job_id],
                        max_power_kw=job.max_power_kw,
                    )
                )

        if not planning_jobs:
            continue

        # Re-optimise using the forecast available at this hour.
        planned_allocation, _ = optimal(
            planning_jobs,
            carbon_forecasts[current_hour],
            capacity_kwh,
        )

        # Commit only this hour's planned allocations.
        for job in planning_jobs:
            amount = planned_allocation.get(
                (job.job_id, current_hour),
                0.0,
            )

            if amount > TOLERANCE:
                allocation[(job.job_id, current_hour)] = amount
                remaining[job.job_id] -= amount

    unmet = {
        job.job_id: (
            remaining[job.job_id]
            if remaining[job.job_id] > TOLERANCE
            else 0.0
        )
        for job in ordered_jobs
    }

    validate_schedule(jobs, allocation, unmet, capacity_kwh)

    return allocation, unmet
