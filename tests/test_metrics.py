
import pytest

from shiftbench.metrics import calculate_metrics


def test_calculate_metrics():
    allocation = {
        ("A", 0): 2,
        ("A", 1): 1,
    }

    unmet = {"A": 1}

    results = calculate_metrics(
        allocation,
        unmet,
        carbon_intensity=[100, 200],
        wet_bulb=[20, 25],
    )

    assert results["total_energy_kwh"] == pytest.approx(3)
    assert results["total_carbon_gco2"] == pytest.approx(400)
    assert results["wet_bulb_weighted_energy_c_kwh"] == pytest.approx(65)
    assert results["energy_weighted_mean_wet_bulb_c"] == pytest.approx(
        65 / 3
    )
    assert results["unmet_energy_kwh"] == pytest.approx(1)


def test_metrics_handle_empty_allocation():
    results = calculate_metrics(
        {},
        {},
        carbon_intensity=[100, 200],
        wet_bulb=[20, 25],
    )

    assert results["total_energy_kwh"] == 0
    assert results["total_carbon_gco2"] == 0
    assert results["wet_bulb_weighted_energy_c_kwh"] == 0
    assert results["energy_weighted_mean_wet_bulb_c"] is None
    assert results["unmet_energy_kwh"] == 0


def test_metrics_reject_negative_allocated_energy():
    with pytest.raises(ValueError):
        calculate_metrics(
            {("A", 0): -2},
            {"A": 0},
            carbon_intensity=[100],
            wet_bulb=[20],
        )


def test_metrics_reject_short_carbon_series():
    with pytest.raises(ValueError):
        calculate_metrics(
            {("A", 1): 2},
            {"A": 0},
            carbon_intensity=[100],
            wet_bulb=[20, 25],
        )


def test_metrics_reject_short_wet_bulb_series():
    with pytest.raises(ValueError):
        calculate_metrics(
            {("A", 1): 2},
            {"A": 0},
            carbon_intensity=[100, 200],
            wet_bulb=[20],
        )
