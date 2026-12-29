
import pytest

from shiftbench.jobs import Job


def test_valid_job_can_be_created():
    job = Job(
        job_id="J001",
        arrival=0,
        deadline=5,
        energy_kwh=10,
        max_power_kw=3,
    )

    assert job.job_id == "J001"
    assert job.energy_kwh == 10


def test_empty_job_id_is_rejected():
    with pytest.raises(ValueError):
        Job("", 0, 5, 10, 3)


def test_invalid_deadline_is_rejected():
    with pytest.raises(ValueError):
        Job("J002", 5, 5, 10, 3)


def test_negative_energy_is_rejected():
    with pytest.raises(ValueError):
        Job("J003", 0, 5, -10, 3)


def test_impossible_energy_requirement_is_rejected():
    with pytest.raises(ValueError):
        Job("J004", 0, 2, 10, 3)
