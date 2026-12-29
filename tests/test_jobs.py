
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


def test_whitespace_job_id_is_rejected():
    with pytest.raises(ValueError):
        Job("   ", 0, 5, 10, 3)


def test_invalid_deadline_is_rejected():
    with pytest.raises(ValueError):
        Job("J002", 5, 5, 10, 3)


def test_negative_energy_is_rejected():
    with pytest.raises(ValueError):
        Job("J003", 0, 5, -10, 3)


def test_impossible_energy_requirement_is_rejected():
    with pytest.raises(ValueError):
        Job("J004", 0, 2, 10, 3)


@pytest.mark.parametrize("energy", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_energy_is_rejected(energy):
    with pytest.raises(ValueError):
        Job("J005", 0, 5, energy, 3)


@pytest.mark.parametrize("power", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_power_is_rejected(power):
    with pytest.raises(ValueError):
        Job("J006", 0, 5, 5, power)


@pytest.mark.parametrize("arrival", [0.5, True])
def test_invalid_arrival_type_is_rejected(arrival):
    with pytest.raises(ValueError):
        Job("J007", arrival, 5, 5, 3)


@pytest.mark.parametrize("deadline", [5.5, True])
def test_invalid_deadline_type_is_rejected(deadline):
    with pytest.raises(ValueError):
        Job("J008", 0, deadline, 5, 3)


def test_boolean_energy_is_rejected():
    with pytest.raises(ValueError):
        Job("J009", 0, 5, True, 3)


def test_boolean_power_is_rejected():
    with pytest.raises(ValueError):
        Job("J010", 0, 5, 5, True)
