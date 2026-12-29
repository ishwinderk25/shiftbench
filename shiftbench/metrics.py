
"""Performance metrics for ShiftBench."""

import math
from collections.abc import Mapping, Sequence


def calculate_metrics(
    allocation: Mapping[tuple[str, int], float],
    unmet: Mapping[str, float],
    carbon_intensity: Sequence[float],
    wet_bulb: Sequence[float],
) -> dict[str, float | None]:
    """Calculate energy, carbon, water-proxy and unmet-energy metrics.

    Carbon intensity is measured in gCO2/kWh.
    Wet-bulb values are measured in degrees Celsius.

    The wet-bulb metrics are stylised proxies, not actual water consumption.
    """

    if not all(
        math.isfinite(value) and value >= 0
        for value in carbon_intensity
    ):
        raise ValueError(
            "Carbon intensities must be finite and non-negative"
        )

    if not all(math.isfinite(value) for value in wet_bulb):
        raise ValueError("Wet-bulb values must be finite")

    if any(
        isinstance(hour, bool)
        or not isinstance(hour, int)
        or hour < 0
        for _, hour in allocation
    ):
        raise ValueError("Allocation hours must be non-negative integers")

    if allocation:
        last_hour = max(hour for _, hour in allocation)

        if last_hour >= len(carbon_intensity):
            raise ValueError("Carbon intensity data does not cover allocation")

        if last_hour >= len(wet_bulb):
            raise ValueError("Wet-bulb data does not cover allocation")

    if any(
        not math.isfinite(amount) or amount < 0
        for amount in allocation.values()
    ):
        raise ValueError("Allocated energy must be finite and non-negative")

    if any(
        not math.isfinite(amount) or amount < 0
        for amount in unmet.values()
    ):
        raise ValueError("Unmet energy must be finite and non-negative")

    total_energy = sum(allocation.values())

    total_carbon = sum(
        amount * carbon_intensity[hour]
        for (_, hour), amount in allocation.items()
    )

    wet_bulb_exposure = sum(
        amount * wet_bulb[hour]
        for (_, hour), amount in allocation.items()
    )

    if total_energy > 0:
        mean_wet_bulb = wet_bulb_exposure / total_energy
    else:
        mean_wet_bulb = None

    total_unmet = sum(unmet.values())

    return {
        "total_energy_kwh": total_energy,
        "total_carbon_gco2": total_carbon,
        "wet_bulb_weighted_energy_c_kwh": wet_bulb_exposure,
        "energy_weighted_mean_wet_bulb_c": mean_wet_bulb,
        "unmet_energy_kwh": total_unmet,
    }
