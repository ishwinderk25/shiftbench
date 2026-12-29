
import pytest

from shiftbench.jobs import Job
from shiftbench.validation import validate_schedule


def make_job():
    return Job(
        job_id="A",
        arrival=0,
        deadline=3,
        energy_kwh=2,
        max_power_kw=1,
    )


def test_validator_accepts_complete_schedule():
    job = make_job()

    allocation = {
        ("A", 0): 1,
        ("A", 1): 1,
    }
    unmet = {"A": 0.0}

    validate_schedule([job], allocation, unmet, 2)


def test_validator_accepts_partial_schedule():
    job = make_job()

    allocation = {("A", 0): 1}
    unmet = {"A": 1}

    validate_schedule([job], allocation, unmet, 2)


def test_validator_accepts_empty_workload():
    validate_schedule([], {}, {}, 2)


def test_validator_rejects_unknown_job():
    with pytest.raises(ValueError, match="unknown job"):
        validate_schedule(
            [make_job()],
            {("B", 0): 1},
            {"A": 2},
            2,
        )

def test_validator_rejects_allocation_before_arrival():
    job = Job(
        job_id="A",
        arrival=2,
        deadline=5,
        energy_kwh=2,
        max_power_kw=1,
    )

    with pytest.raises(ValueError, match="outside job availability"):
        validate_schedule(
            [job],
            {("A", 1): 1},
            {"A": 1},
            2,
        )


def test_validator_rejects_allocation_after_deadline():
    job = make_job()

    with pytest.raises(ValueError, match="outside job availability"):
        validate_schedule(
            [job],
            {("A", 3): 1},
            {"A": 1},
            2,
        )


def test_validator_rejects_excessive_job_power():
    job = make_job()

    with pytest.raises(ValueError, match="maximum power"):
        validate_schedule(
            [job],
            {("A", 0): 2},
            {"A": 0},
            2,
        )


def test_validator_rejects_excessive_site_capacity():
    job_a = make_job()
    job_b = Job("B", 0, 3, 2, 1)

    with pytest.raises(ValueError, match="site capacity"):
        validate_schedule(
            [job_a, job_b],
            {("A", 0): 1, ("B", 0): 1},
            {"A": 1, "B": 1},
            1,
        )


def test_validator_rejects_incorrect_unmet_energy():
    job = make_job()

    with pytest.raises(ValueError, match="does not equal"):
        validate_schedule(
            [job],
            {("A", 0): 1},
            {"A": 0},
            2,
        )


def test_validator_rejects_missing_unmet_entry():
    with pytest.raises(ValueError, match="exactly one entry"):
        validate_schedule(
            [make_job()],
            {},
            {},
            2,
        )


def test_validator_rejects_negative_unmet_energy():
    with pytest.raises(ValueError, match="non-negative"):
        validate_schedule(
            [make_job()],
            {("A", 0): 1},
            {"A": -1},
            2,
        )


def test_validator_rejects_non_finite_allocation():
    with pytest.raises(ValueError, match="finite and non-negative"):
        validate_schedule(
            [make_job()],
            {("A", 0): float("nan")},
            {"A": 2},
            2,
        )


def test_validator_rejects_duplicate_job_ids():
    job_a = make_job()
    job_b = make_job()

    with pytest.raises(ValueError, match="unique"):
        validate_schedule(
            [job_a, job_b],
            {},
            {"A": 2},
            2,
        )
