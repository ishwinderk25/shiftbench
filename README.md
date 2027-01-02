
# ShiftBench

**A reproducible simulation of carbon-aware data-centre scheduling under forecast uncertainty, with a wet-bulb proxy evaluation and linear-programming benchmark.**

ShiftBench is a Python research software project comparing scheduling policies for a small, synthetic data-centre workload. It examines operational carbon outcomes under different scheduling strategies and forecast-noise scenarios. It also evaluates a stylised wet-bulb-temperature-related exposure metric.

The project is designed for reproducibility and transparent comparison. It does not use real data-centre operational data.

## Research questions

This version investigates:

1. How do different scheduling policies perform on the defined synthetic workload?
2. How does increasing carbon-forecast uncertainty affect rolling-horizon scheduling performance?
3. How do the resulting schedules compare under a stylised wet-bulb-temperature-related exposure metric?

The current workload is fixed. This release does not test how changing workload flexibility affects outcomes.

## Scheduling policies

Four scheduling policies and one optimisation benchmark are implemented:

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

The site's maximum power capacity is 2 kW.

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
- FIFO, Greedy, and Threshold report unmet energy. The LP and Rolling Horizon require a feasible workload and raise an error otherwise.

These information assumptions mean that the policies do not operate under identical information conditions.

## Forecast uncertainty

Rolling Horizon uses synthetic forecasts generated with a seeded random-number generator.

The experiment considers four noise-scale settings:

- 0.00
- 0.10
- 0.25
- 0.50

For a future hour at lead time `L`, the forecast is generated using a multiplicative Gaussian error with standard deviation:

`noise_scale × L`

The current hour is treated as known exactly.

Forecast values are clipped at zero, so the resulting error distribution can be positively biased. The forecast model is synthetic and is not calibrated against real-world forecasting errors.

Schedules are evaluated against the actual carbon-intensity sequence, not their forecasts.

## Forecast sensitivity results

The sensitivity experiment uses **5,000 random seeds per noise level**.

The LP perfect-information benchmark produces 860.00 gCO2 for the defined workload.

| Forecast noise | Mean carbon (gCO2) | Std. dev. (gCO2) | Minimum (gCO2) | Maximum (gCO2) | Mean wet-bulb exposure (°C·kWh) | Mean unmet energy (kWh) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 860.00 | 0.00 | 860.00 | 860.00 | 144.00 | 0.00 |
| 0.10 | 876.12 | 36.78 | 860.00 | 960.00 | 142.71 | 0.00 |
| 0.25 | 895.36 | 51.05 | 860.00 | 1260.00 | 141.25 | 0.00 |
| 0.50 | 916.72 | 82.49 | 860.00 | 1260.00 | 140.50 | 0.00 |

Standard deviations are sample standard deviations across the 5,000 runs at each noise level.

### Interpretation

For this fixed synthetic workload:

- At zero forecast noise, Rolling Horizon matches the LP benchmark at 860.00 gCO2.
- Mean carbon emissions increase as the forecast-noise setting increases.
- The standard deviation also increases, indicating greater variability in outcomes.
- The maximum observed carbon outcome reaches 1,260.00 gCO2 at noise levels 0.25 and 0.50.
- Mean unmet energy remains zero across all four noise levels.

These findings illustrate how forecast uncertainty can affect scheduling outcomes in this particular simulation. They should not be interpreted as estimates of real-world data-centre performance.

The wet-bulb exposure values are reported as a separate stylised proxy. They do not demonstrate reduced water consumption or establish a general carbon-water trade-off.

## Metrics

ShiftBench reports:

- **Total energy (kWh):** energy delivered by the schedule.
- **Total carbon (gCO2):** operational carbon calculated from delivered energy and carbon intensity.
- **Wet-bulb weighted energy exposure (°C·kWh):** a stylised temperature-related exposure proxy.
- **Energy-weighted mean wet-bulb temperature (°C):** average wet-bulb temperature weighted by delivered energy.
- **Unmet energy (kWh):** workload energy not delivered by its deadline.

The wet-bulb metrics are not measurements or estimates of actual water consumption.

Carbon results should be interpreted alongside delivered and unmet energy. A policy that leaves work unfinished should not be treated as directly comparable to one that completes the workload.

## LP benchmark and interpretation

The LP benchmark minimises carbon emissions for the defined workload under the scheduling constraints and actual carbon-intensity sequence.

It provides a perfect-information reference for the carbon objective. Rolling Horizon uses forecasts instead, while Greedy and Threshold also use the actual future carbon sequence.

The comparison therefore illustrates policy behaviour under the stated information assumptions; it is not a controlled comparison in which every policy receives identical information.

## Reproducibility

The project uses Python 3.12, NumPy, SciPy, and pytest.

Install the pinned dependencies from the repository root:

```bash
python -m pip install -r requirements.txt
```

Run the tests:

```bash
python -m pytest -v
```

Run the baseline and full forecast sensitivity experiment:

```bash
python -m experiments.run_all
```

The full forecast sensitivity experiment uses 5,000 seeds per noise level. Fixed seeds make the results reproducible.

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

ShiftBench v0.1.0.

## License

This project is released under the MIT License. See [LICENSE](LICENSE).
