
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Job:
    job_id: str
    arrival: int
    deadline: int
    energy_kwh: float
    max_power_kw: float

    def __post_init__(self):
        if not isinstance(self.job_id, str) or not self.job_id.strip():
            raise ValueError("Job ID must be a non-empty string.")

        if (
            isinstance(self.arrival, bool)
            or not isinstance(self.arrival, int)
        ):
            raise ValueError("Arrival time must be an integer.")

        if (
            isinstance(self.deadline, bool)
            or not isinstance(self.deadline, int)
        ):
            raise ValueError("Deadline must be an integer.")

        if self.arrival < 0:
            raise ValueError("Arrival time cannot be negative.")

        if self.deadline <= self.arrival:
            raise ValueError("Deadline must be after arrival.")

        if (
            isinstance(self.energy_kwh, bool)
            or not isinstance(self.energy_kwh, (int, float))
            or not math.isfinite(self.energy_kwh)
            or self.energy_kwh <= 0
        ):
            raise ValueError(
                "Energy requirement must be a finite positive number."
            )

        if (
            isinstance(self.max_power_kw, bool)
            or not isinstance(self.max_power_kw, (int, float))
            or not math.isfinite(self.max_power_kw)
            or self.max_power_kw <= 0
        ):
            raise ValueError(
                "Maximum power must be a finite positive number."
            )

        available_energy = (
            self.deadline - self.arrival
        ) * self.max_power_kw

        if self.energy_kwh > available_energy and not math.isclose(
            self.energy_kwh,
            available_energy,
            rel_tol=1e-9,
            abs_tol=1e-9,
        ):
            raise ValueError(
                "Job requires more energy than its "
                "available time and power allow."
            )
