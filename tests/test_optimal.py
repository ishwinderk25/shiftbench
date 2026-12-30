
import pytest

from shiftbench.jobs import Job
from shiftbench.optimal import optimal


def make_job(job_id="A", arrival=0, deadline=3, energy=2, power=1):
    return Job(
        job_id=job_id,
        arrival=arrival,
        deadline=deadline,
        energy_kwh=energy,
        max_power_kw=power,
    )


def test_optimal_chooses_cleanest_hours():
    job = make_job(energy=2, power=1)

    allocation, unmet = optimal(
        [job],
        [300, 100, 50],
        capacity_kwh=2,
    )

    assert allocation == {
        ("A", 1): pytest.approx(1),
        ("A", 2): pytest.approx(1),
    }
    assert unmet == {"A": 0.0}


def test_optimal_respects_site_capacity():
    jobs = [
        make_job("A", deadline=2, energy=2, power=2),
        make_job("B", deadline=2, energy=2, power=2),
    ]

    allocation, unmet = optimal(
        jobs,
        [50, 100],
        capacity_kwh=2,
    )

    for hour in range(2):
        total = sum(
            amount
            for (job_id, t), amount in allocation.items()
            if t == hour
        )
        assert total <= 2 + 1e-9

    assert unmet == {"A": 0.0, "B": 0.0}


def test_optimal_respects_job_power_limit():
    job = make_job(deadline=3, energy=3, power=1)

    allocation, unmet = optimal(
        [job],
        [10, 20, 30],
        capacity_kwh=5,
    )

    assert all(amount <= 1 + 1e-9 for amount in allocation.values())
    assert sum(allocation.values()) == pytest.approx(3)
    assert unmet == {"A": 0.0}


def test_optimal_rejects_infeasible_schedule():
    job = make_job(
        deadline=3,
        energy=3,
        power=2,
    )

    with pytest.raises(ValueError, match="No feasible schedule"):
        optimal(
            [job],
            [50, 100, 150],
            capacity_kwh=0.5,
        )


def test_optimal_returns_empty_result_for_no_jobs():
    allocation, unmet = optimal(
        [],
        [50, 100, 150],
        capacity_kwh=2,
    )

    assert allocation == {}
    assert unmet == {}



def test_optimal_water_exposure_range_with_carbon_tie():
    from shiftbench.optimal import optimal_wet_bulb_exposure_range

    job = make_job(
        deadline=2,
        energy=1,
        power=1,
    )

    minimum, maximum = optimal_wet_bulb_exposure_range(
        [job],
        carbon_intensity=[100, 100],
        wet_bulb=[20, 30],
        capacity_kwh=1,
    )

    assert minimum == pytest.approx(20)
    assert maximum == pytest.approx(30)


def test_optimal_water_exposure_range_when_carbon_optimum_is_unique():
    from shiftbench.optimal import optimal_wet_bulb_exposure_range

    job = make_job(
        deadline=2,
        energy=1,
        power=1,
    )

    minimum, maximum = optimal_wet_bulb_exposure_range(
        [job],
        carbon_intensity=[100, 200],
        wet_bulb=[20, 30],
        capacity_kwh=1,
    )

    assert minimum == pytest.approx(20)
    assert maximum == pytest.approx(20)




