# ShiftBench

**Carbon- and water-aware scheduling simulation with forecast uncertainty and LP benchmarking.**

ShiftBench is a reproducible Python simulation that investigates how scheduling flexible data-centre workloads can affect carbon emissions and a stylised water-related proxy under different carbon signals and forecast uncertainty.

## Research questions

1. How does workload scheduling flexibility affect operational carbon emissions?
2. How does forecast uncertainty affect the performance of rolling-horizon scheduling?
3. Can carbon-aware scheduling produce different outcomes for a water-related environmental proxy?

## Scheduling policies

ShiftBench compares five approaches:

- **FIFO:** schedules jobs in first-in, first-out order.
- **Greedy:** prioritises the available hours with the lowest carbon intensity.
- **Threshold:** schedules jobs only when carbon intensity is at or below a specified threshold.
- **Rolling Horizon:** repeatedly optimises the near-term schedule using forecasts, then executes the current-hour decision.
- **Linear Programming (LP):** calculates a perfect-information benchmark using the actual carbon signal.

## Metrics

The simulation reports:

- Total energy delivered (kWh).
- Total carbon emissions (gCO₂).
- Wet-bulb-temperature-weighted energy exposure (°C·kWh).
- Energy-weighted mean wet-bulb temperature (°C).
- Unmet workload energy (kWh).

The wet-bulb metrics are stylised environmental proxies. They do **not** represent measured water consumption or water withdrawal.

## Forecast uncertainty experiment

Rolling-horizon performance is evaluated at four forecast-noise levels:

- 0.00
- 0.10
- 0.25
- 0.50

Each level is evaluated across ten deterministic random seeds. Forecast errors increase with forecast lead time. The experiments use synthetic forecasts and are not calibrated against real operational forecast errors.

Schedules are evaluated using the actual carbon and wet-bulb signals, not the forecasts.

## Baseline experiment

The baseline experiment compares all five scheduling approaches on a shared synthetic workload.

The LP benchmark has perfect information about the actual carbon signal. Rolling Horizon uses forecasts, so this comparison involves different information assumptions.

## Reproducibility

The project uses Python, NumPy, SciPy, and pytest.

The automated test suite runs through GitHub Actions. The workflow also executes the synthetic experiments.

To run the tests locally:

```bash
python -m pip install pytest numpy scipy
python -m pytest -v
```

To run the experiments:

```bash
python -m experiments.run_all
```

## Limitations

- The workload is small and synthetic.
- The simulation represents one stylised data-centre site.
- Forecast errors are artificially generated rather than empirically calibrated.
- The LP benchmark uses perfect information, unlike the forecast-based rolling-horizon policy.
- The wet-bulb exposure metric is a proxy, not a direct measure of water consumption.
- Results should not be interpreted as evidence of performance in real data-centre operations.

## Project status

ShiftBench is being developed as a reproducible research and computational simulation project.

**Current development target:** v0.1

## License

See [LICENSE](LICENSE).
