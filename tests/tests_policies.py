
from shiftbench.jobs import Job
from shiftbench.policies import fifo


def test_fifo_shares_capacity_in_order():
    a = Job(job_id="A", arrival=0, deadline=3, energy_kwh=3, max_power_kw=3)
    b = Job(job_id="B", arrival=0, deadline=3, energy_kwh=3, max_power_kw=3)

    allocation, unmet = fifo([b, a], capacity_kwh=4)

    assert allocation == {("A", 0): 3, ("B", 0): 1, ("B", 1): 2}
    assert unmet == {"A": 0.0, "B": 0.0}


def test_fifo_reports_missed_deadline():
    a = Job(job_id="A", arrival=0, deadline=10, energy_kwh=2, max_power_kw=1)
    b = Job(job_id="B", arrival=0, deadline=2, energy_kwh=2, max_power_kw=1)

    _, unmet = fifo([a, b], capacity_kwh=1)

    assert unmet == {"A": 0.0, "B": 2}


def test_fifo_respects_job_maximum_power():
    job = Job("A", 0, 3, 5, 2)

    allocation, unmet = fifo([job], capacity_kwh=10)

    assert allocation[("A", 0)] == 2
    assert allocation[("A", 1)] == 2
    assert allocation[("A", 2)] == 1
    assert unmet["A"] == 0.0


def test_fifo_does_not_schedule_before_arrival():
    job = Job("A", 2, 5, 2, 2)

    allocation, unmet = fifo([job], capacity_kwh=5)

    assert ("A", 0) not in allocation
    assert ("A", 1) not in allocation
    assert allocation[("A", 2)] == 2
    assert unmet["A"] == 0.0
