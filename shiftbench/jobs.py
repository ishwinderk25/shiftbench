
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    job_id: str
    arrival: int
    deadline: int
    energy_kwh: float
    max_power_kw: float

    def __post_init__(self):
        if not self.job_id:
            raise ValueError("Job ID cannot be empty.")

        if self.arrival < 0:
            raise ValueError("Arrival time cannot be negative.")

        if self.deadline <= self.arrival:
            raise ValueError("Deadline must be after arrival.")

        if self.energy_kwh <= 0:
            raise ValueError("Energy requirement must be positive.")

        if self.max_power_kw <= 0:
            raise ValueError("Maximum power must be positive.")

        available_energy = (
            self.deadline - self.arrival
        ) * self.max_power_kw

        if self.energy_kwh > available_energy:
            raise ValueError(
                "Job requires more energy than its "
                "available time and power allow."
            )
