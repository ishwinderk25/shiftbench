
"""Shared validation for ShiftBench scheduling outputs."""

import math

from shiftbench.jobs import Job

TOLERANCE = 1e-9


def validate_schedule(
    jobs: list[Job],
    allocation: dict[tuple[str, int], float],
    unmet: dict[str, float],
    capacity_kwh: float,
) -> None:
    """Check whether a scheduling policy returned a valid result."""

    if not isinstance(jobs, list):
        raise ValueError("jobs must be a list")

    if not isinstance(allocation, dict):
        raise ValueError("allocation must be a dictionary")

    if not isinstance(unmet, dict):
        raise ValueError("unmet must be a dictionary")

    if (
        isinstance(capacity_kwh, bool)
        or not isinstance(capacity_kwh, (int, float))
        or not math.isfinite(capacity_kwh)
        or capacity_kwh <= 0
    ):
        raise ValueError("capacity_kwh must be finite and positive")

    if not all(isinstance(job, Job) for job in jobs):
        raise ValueError("Every item in jobs must be a Job")

    job_ids = [job.job_id for job in jobs]

    if len(set(job_ids)) != len(job_ids):
        raise ValueError("job_id values must be unique")

    if set(unmet) != set(job_ids):
        raise ValueError("unmet must contain exactly one entry per job")

    remaining = {job_id: 0.0 for job_id in job_ids}
    hourly_totals = {}

    for (job_id, hour), amount in allocation.items():

        if job_id not in remaining:
            raise ValueError("Allocation contains an unknown job ID")

        if (
            isinstance(hour, bool)
            or not isinstance(hour, int)
            or hour < 0
        ):
            raise ValueError("Allocation hours must be non-negative integers")

        if (
            isinstance(amount, bool)
            or not isinstance(amount, (int, float))
            or not math.isfinite(amount)
            or amount < 0
        ):
            raise ValueError("Allocation amounts must be finite and non-negative")

        job = next(job for job in jobs if job.job_id == job_id)

        if not job.arrival <= hour < job.deadline:
            raise ValueError("Allocation occurs outside job availability")

        if amount > job.max_power_kw + TOLERANCE:
            raise ValueError("Allocation exceeds job maximum power")

        remaining[job_id] += amount
        hourly_totals[hour] = hourly_totals.get(hour, 0.0) + amount

    for hour, total in hourly_totals.items():
        if total > capacity_kwh + TOLERANCE:
            raise ValueError("Allocation exceeds site capacity")

    for job in jobs:
        reported_unmet = unmet[job.job_id]

        if (
            isinstance(reported_unmet, bool)
            or not isinstance(reported_unmet, (int, float))
            or not math.isfinite(reported_unmet)
            or reported_unmet < 0
        ):
            raise ValueError("Unmet energy must be finite and non-negative")

        total = remaining[job.job_id] + reported_unmet

        if not math.isclose(
            total,
            job.energy_kwh,
            rel_tol=0,
            abs_tol=TOLERANCE,
        ):
            raise ValueError(
                f"Delivered plus unmet energy does not equal "
                f"required energy for job {job.job_id}"
            )
