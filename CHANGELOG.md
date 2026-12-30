# Changelog

All notable changes to ShiftBench are documented in this file.

## [0.1.0] - 2026-12-31

### Added

- Synthetic workload generation for reproducible scheduling experiments.
- FIFO scheduling policy.
- Greedy carbon-aware scheduling policy.
- Carbon-threshold scheduling policy.
- Rolling-horizon scheduling with forecast uncertainty.
- Linear programming benchmark using perfect information.
- Energy, carbon, unmet-workload and wet-bulb exposure metrics.
- Forecast sensitivity experiments across four noise levels and ten random seeds.
- Automated tests using pytest.
- GitHub Actions workflow for automated testing and experiment execution.
- Project documentation and software citation metadata.

### Notes

- Experiments use a small synthetic workload.
- Forecast errors are artificially generated and are not calibrated against operational data.
- Wet-bulb exposure is a stylised proxy, not a measurement of water consumption.
- Results are intended as an initial reproducible simulation, not as evidence of real-world data-centre performance.
