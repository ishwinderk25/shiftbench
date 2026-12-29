
import pytest

from shiftbench.jobs import Job
from shiftbench.policies import fifo, greedy


def make_job(job_id="A", arrival=0, deadline=4, energy=2, power=1):
    return Job(
        job_id=job_id,
        arrival=arrival,
        deadline=deadline,
        energy_kwh=energy,
        max_power_kw=power,
    )


# FIFO TESTS


def test_fifo_shares_capacity_in_order():
    a = make_job("A", deadline=3, energy=3, power=3)
    b = make_job("B", deadline=3, energy=3, power=3)

    allocation, unmet = fifo([b, a], capacity_kwh=4)

    assert allocation == {
        ("A", 0): 3,
        ("B", 0): 1,
        ("B", 1): 2,
    }
    assert unmet == {"A": 0.0, "B": 0.0}


def test_fifo_reports_missed_deadline():
    a = make_job("A", deadline=10, energy=2, power=1)
    b = make_job("B", deadline=2, energy=2, power=1)

    _, unmet = fifo([a, b], capacity_kwh=1)

    assert unmet == {"A": 0.0, "B": 2}


def test_fifo_respects_job_maximum_power():
    job = make_job(deadline=3, energy=5, power=2)

    allocation, unmet = fifo([job], capacity_kwh=10)

    assert allocation == {
        ("A", 0): 2,
        ("A", 1): 2,
        ("A", 2): 1,
    }
    assert unmet == {"A": 0.0}


def test_fifo_does_not_schedule_before_arrival():
    job = make_job(arrival=2, deadline=5, energy=2, power=2)

    allocation, unmet = fifo([job], capacity_kwh=5)

    assert ("A", 0) not in allocation
    assert ("A", 1) not in allocation
    assert allocation[("A", 2)] == 2
    assert unmet == {"A": 0.0}


# GREEDY TESTS


def test_greedy_selects_cleanest_hours():
    job = make_job(energy=3, power=2)

    allocation, unmet = greedy(
        [job],
        [300, 100, 200, 50],
        capacity_kwh=10,
    )

    assert allocation == {
        ("A", 3): 2,
        ("A", 1): 1,
    }
    assert unmet == {"A": 0.0}


def test_greedy_respects_job_power_limit():
    job = make_job(deadline=3, energy=5, power=2)

    allocation, unmet = greedy(
        [job],
        [10, 20, 30],
        capacity_kwh=10,
    )

    assert allocation == {
        ("A", 0): 2,
        ("A", 1): 2,
        ("A", 2): 1,
    }
    assert unmet == {"A": 0.0}


def test_greedy_respects_shared_capacity():
    jobs = [
        make_job("A", deadline=2, power=2),
        make_job("B", deadline=2, power=2),
    ]

    allocation, unmet = greedy(
        jobs,
        [10, 50],
        capacity_kwh=3,
    )

    assert allocation == {
        ("A", 0): 2,
        ("B", 0): 1,
        ("B", 1): 1,
    }
    assert unmet == {"A": 0.0, "B": 0.0}


def test_greedy_respects_arrival_and_deadline():
    job = make_job(arrival=1, deadline=3, energy=1)

    allocation, unmet = greedy(
        [job],
        [1, 100, 80, 1],
        capacity_kwh=1,
    )

    assert allocation == {("A", 2): 1}
    assert unmet == {"A": 0.0}


def test_greedy_reports_unmet_energy():
    jobs = [
        make_job("A", deadline=2, energy=1),
        make_job("B", deadline=1, energy=1),
    ]

    allocation, unmet = greedy(
        jobs,
        [10, 20],
        capacity_kwh=1,
    )

    assert allocation == {("A", 0): 1}
    assert unmet == {"A": 0.0, "B": 1}


def test_greedy_ties_are_deterministic():
    jobs = [
        make_job("B", deadline=3),
        make_job("A", deadline=3),
    ]

    expected = {
        ("A", 0): 1,
        ("A", 1): 1,
        ("B", 2): 1,
    }

    for ordering in (jobs, jobs[::-1]):
        allocation, unmet = greedy(
            ordering,
            [100, 100, 100],
            capacity_kwh=1,
        )

        assert allocation == expected
        assert unmet == {"A": 0.0, "B": 1}


def test_greedy_rejects_short_carbon_series():
    with pytest.raises(ValueError):
        greedy(
            [make_job()],
            [100, 200],
            capacity_kwh=1,
        )


def test_greedy_rejects_infinite_capacity():
    with pytest.raises(ValueError):
        greedy(
            [make_job()],
            [100, 200, 300, 400],
            capacity_kwh=float("inf"),
        )
