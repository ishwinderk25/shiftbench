
# ShiftBench

**A reproducible simulation of carbon-aware data-centre scheduling under forecast uncertainty, with a wet-bulb proxy evaluation and linear-programming benchmark.**

ShiftBench is a Python research software project that compares scheduling policies for a small, synthetic data-centre workload. It examines operational carbon outcomes under different scheduling strategies and forecast-noise scenarios. It also evaluates a stylised wet-bulb-temperature-related exposure metric.

The project is designed for reproducibility and transparent comparison. It does not use real data-centre operational data.

## Research questions

This version investigates:

1. How do different scheduling policies perform on the defined synthetic workload?
2. How does increasing carbon-forecast uncertainty affect rolling-horizon scheduling performance?
3. How do the schedules compare under a stylised wet-bulb-temperature-related exposure metric?

The current workload is fixed. This release does not test how changing workload flexibility affects outcomes.

## Scheduling policies

Five approaches are implemented:

- **FIFO:** schedules jobs in arrival order.
- **Greedy:** assigns jobs to their cleanest eligible hours, using the actual carbon signal.
- **Threshold:** schedules jobs only during hours at or below a specified carbon threshold, using the actual carbon signal.
- **Rolling Horizon:** repeatedly solves a linear-programming scheduling problem using the latest available carbon forecast.
- **LP benchmark:** solves the scheduling problem using the actual carbon signal across the full horizon.

The LP benchmark represents a perfect-information comparison, not a forecast-based operational policy.

## Experimental setup

The baseline experiment uses three synthetic jobs over a four-hour scheduling horizon.

| Job | Arrival hour | Deadline | Energy (kWh) | Maximum power (kW) |
|---|---:|---:|---:|---:|
| A | 0 | 4 | 2 | 1 |
| B | 1 | 4 | 2 | 1 |
| C | 0 | 3 | 2 | 1 |

Site capacity is 2 kWh per hour.

The carbon-intensity sequence is:

`[300, 100, 250, 80]` gCO2/kWh.

The wet-bulb-temperature sequence is:

`[20, 22, 24, 26]` °C.

The threshold policy uses a threshold of 150 gCO2/kWh.

### Scheduling assumptions

- Hour `t` represents the interval `[t, t + 1)`.
- A job can run when `arrival <= t < deadline`.
- Deadlines are exclusive: a job cannot execute during its deadline hour.
- One hour of execution at 1 kW delivers 1 kWh.
- All jobs and their arrival times are known to every policy from the start.
- Rolling Horizon knows the current hour's carbon intensity exactly and uses forecasts for future hours.
- Greedy and Threshold use the actual future carbon sequence, giving them perfect information about carbon intensity.
- The LP benchmark also uses the actual carbon sequence.
- Rolling Horizon plans across the entire remaining scheduling horizon, then executes only the current hour's decision before replanning.
- A schedule may leave energy unmet when a policy does not allocate enough eligible capacity. Unmet energy is reported rather than silently treated as completed work.

These information assumptions mean that the policies do not operate under identical information conditions.

## Forecast uncertainty

Rolling Horizon uses synthetic forecasts generated with a seeded random-number generator.

The experiment considers noise-scale settings:

- 0.00
- 0.10
- 0.25
- 0.50

For a future hour at lead time `L`, the forecast is generated using a multiplicative Gaussian error with standard deviation:

`noise_scale × L`

The current hour is treated as known exactly.

Forecast values are clipped at zero, so the resulting error distribution can be positively biased. The forecast model is synthetic and is not calibrated against real-world forecasting errors.

Schedules are evaluated against the actual carbon-intensity sequence, not their forecasts.

## Metrics

ShiftBench reports:

- **Total energy (kWh):** energy delivered by the schedule.
- **Total carbon (gCO2):** operational carbon calculated from delivered energy and carbon intensity.
- **Wet-bulb weighted energy exposure (°C·kWh):** a stylised temperature-related exposure proxy.
- **Energy-weighted mean wet-bulb temperature (°C):** average wet-bulb temperature weighted by delivered energy.
- **Unmet energy (kWh):** workload energy not delivered by its deadline.

The wet-bulb metrics are not measurements or estimates of actual water consumption. They are included as a simplified environmental proxy.

Carbon results should be interpreted alongside delivered and unmet energy. A policy that leaves work unfinished should not be treated as directly comparable to one that completes the workload.

## LP benchmark and interpretation

The LP benchmark minimises carbon emissions for the defined workload under the scheduling constraints and actual carbon-intensity sequence.

It provides a perfect-information reference for the carbon objective. Rolling Horizon uses forecasts instead, while Greedy and Threshold also use the actual future carbon sequence.

The comparison therefore illustrates policy behaviour under the stated information assumptions; it is not a controlled comparison in which every policy receives identical information.

## Reproducibility

The project uses Python, NumPy, SciPy, and pytest.

Run the tests from the repository root:

```bash
python -m pytest -v
```

Run the experiment:

```bash
python -m experiments.run_all
```

The forecast experiments use fixed random seeds so that results can be reproduced.

## Limitations

- The workload is small, synthetic, and fixed.
- The experiment represents one stylised data-centre site.
- Forecast errors are artificial and not empirically calibrated.
- Forecast clipping at zero can introduce positive bias.
- Job arrivals are assumed to be known in advance.
- Greedy, Threshold, and the LP benchmark use actual future carbon values.
- The wet-bulb sequence is stylised and does not represent measured site conditions or water consumption.
- The results should not be generalised to real data-centre operations without further validation.

## Project status

ShiftBench is being prepared for its initial `v0.1.0` release.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
