
# Changelog

All notable changes to ShiftBench are documented here.

## [0.1.0] - 2027-01-02

### Added
- Four scheduling policies (FIFO, Greedy, Threshold, and Rolling Horizon), evaluated against an LP      benchmark.
- Shared job and schedule validation.
- Carbon-emissions and wet-bulb-related exposure metrics.
- Synthetic workload and carbon-intensity experiment.
- Reproducible carbon-forecast generation with configurable forecast uncertainty.
- Forecast sensitivity experiments across four noise levels and 5,000 random seeds per noise level.
- Automated regression and validation tests.
- GitHub Actions workflow for testing and experiment execution.
- Pinned Python dependencies.

### Methodological scope
- Fixed synthetic workload with three jobs and a four-hour horizon.
- Rolling Horizon uses updated forecasts and repeated LP optimisation.
- LP benchmark uses the actual carbon-intensity sequence.
- Wet-bulb exposure is a stylised proxy, not a measurement of water consumption.

### Limitations
- No real data-centre operational dataset is included.
- Forecast errors are synthetic and not empirically calibrated.
- The workload and wet-bulb sequence are fixed.
- Scheduling policies do not all have identical information.

### License
- MIT License.
