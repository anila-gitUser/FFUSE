# Running Fault Injection Tests with Workloads

## Overview

This document explains how to run fault injection tests on scientific computing workloads (LAMMPS and ResNet-50) and view the consolidated results in an HTML report.

## Architecture

The fault injection framework supports scientific computing workloads through a unified test harness:

- **Single orchestration script**: `orchestrate_tests.sh` manages all phases
- **Unified test harness**: `test_harness.py` runs all workloads for each phase
- **Consolidated results**: All workload results saved in same JSON file with `workload_type` field
- **Workload HTML report**: `generate_html_report.py` displays aggregate and per-workload metrics

## Quick Start

### 1. Run a Single Phase (e.g., Baseline)

```bash
cd /path/to/fault_injection_fuse

# Run baseline phase (all workloads)
./test_results/orchestrate_tests.sh baseline

# Run errors phase
./test_results/orchestrate_tests.sh errors

# Run all phases
./test_results/orchestrate_tests.sh all
```

### 2. Generate HTML Report

```bash
# Navigate to test results directory
cd test_results

# Generate report
python generate_html_report.py

# View report in browser
firefox report.html
# or
xdg-open report.html
```

## How Tests Work

### Phase Execution Flow

For each of the 7 phases (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption):

1. **Mount FUSE** with phase-specific fault injection configuration
2. **Run LAMMPS tests** through FUSE mount
3. **Run ResNet-50 tests** through FUSE mount (in same phase)
4. **Collect results** - both saved to `test_results_{phase}.json`
5. **Stop FUSE**
6. **Next phase** with different configuration

### Test Methods Per Phase

Each phase runs workload-specific test methods:

```python
# Phase 1: Baseline
- run_phase1_baseline_lammps()   # LAMMPS baseline test
- run_phase1_baseline_resnet()   # ResNet-50 baseline test

# Phase 2: Error Injection
- run_phase2_errors_lammps()    # LAMMPS error tests
- run_phase2_errors_resnet()    # ResNet-50 error tests

# ... similar for all 7 phases
```

## Results Structure

### JSON Result Files

Each phase produces a JSON file with results from all workloads:

```json
[
  {
    "test_id": "baseline_lammps",
    "workload_type": "lammps",
    "phase": "phase_1_baseline",
    "application_crashed": false,
    "execution_time_ms": 123.45,
    "data_integrity_ok": true,
    ...
  },
  {
    "test_id": "baseline_resnet",
    "workload_type": "resnet",
    "phase": "phase_1_baseline",
    "application_crashed": false,
    "execution_time_ms": 456.78,
    "data_integrity_ok": true,
    ...
  }
]
```

### Merged Results

```bash
test_results/
├── test_results_baseline.json          # Phase 1: LAMMPS + ResNet-50
├── test_results_errors.json            # Phase 2: LAMMPS + ResNet-50
├── test_results_short_io.json          # Phase 3: LAMMPS + ResNet-50
├── test_results_transient.json         # Phase 4: LAMMPS + ResNet-50
├── test_results_cascading.json         # Phase 5: LAMMPS + ResNet-50
├── test_results_delayed_injection.json # Phase 6: LAMMPS + ResNet-50
├── test_results_silent_corruption.json # Phase 7: LAMMPS + ResNet-50
├── test_results_merged.json            # All phases combined
├── test_summary.json                   # Aggregate statistics
└── report.html                         # Workload HTML report
```

## HTML Report Sections

The enhanced HTML report includes:

### 1. Executive Summary
- Total tests across all workloads
- Aggregate crash rate, silent failure rate
- Overall data integrity

### 2. Workload Comparison Table
- **LAMMPS (Molecular Dynamics)**: Simulation checkpoint I/O
- **ResNet-50 (Deep Learning)**: Model checkpoint I/O

Shows per-workload metrics:
- Crash rate
- Silent failure rate
- Data integrity rate
- Error detection rate

### 3. Actual Results by Test Phase
For each phase, displays:
- Aggregate metrics
- Workload breakdown (LAMMPS, ResNet-50)
- Color-coded status indicators

### 4. Phase Detail Sections
Config descriptions and actual results for each phase with workload-specific metrics

### 5. Robustness Metrics
- FIORE Score (Failure-to-Information Ratio)
- Target ranges and interpretations

### 6. Recommendations
Workload-specific improvement suggestions based on test results

## Running Specific Workloads

To run tests for only certain workloads, modify `test_harness.py`:

```python
# Example: Run only LAMMPS tests in a phase
def run_phase1_baseline(self):
    self.run_phase1_baseline_lammps()
    # Comment out ResNet-50 test
    # self.run_phase1_baseline_resnet()
```

Or create workload-specific test harness files:

```bash
# Run LAMMPS-only tests
python test_harness_lammps.py baseline

# Run ResNet-50-only tests
python test_harness_resnet.py baseline
```

## Interpreting Results

### Crash Rate Comparison

| Workload | Expected Behavior | Interpretation |
|----------|------------------|----------------|
| LAMMPS | Application-level checkpointing | Depends on checkpoint library error handling |
| ResNet-50 | Model save/load error handling | Framework-level error recovery |

### Key Metrics

- **FIORE Score < 0.2**: Excellent (failures provide information)
- **Crash Rate < 5%**: Acceptable
- **Silent Failure Rate = 0%**: Critical (corruption must be detected)
- **Error Detection Rate > 90%**: Good

### Visual Indicators in Report

- 🔴 Red: Critical issue (crash rate > 5%, silent failures)
- 🟡 Yellow: Warning (crash rate > 0%, low detection rate)
- 🟢 Green: Good (meets targets)

## Example: Running All Phases

```bash
#!/bin/bash

# 1. Setup environment (builds FUSE, creates directories)
./test_results/orchestrate_tests.sh setup

# 2. Run all 7 phases sequentially
./test_results/orchestrate_tests.sh all

# 3. Analyze results (generates research_findings.json)
./test_results/orchestrate_tests.sh analyze

# 4. Generate HTML report with workload comparison
cd test_results
python generate_html_report.py

# 5. View report
xdg-open report.html
```

## Troubleshooting

### Issue: IOR Not Found

```bash
# Check IOR installation
which ior

# If not found, install IOR
cd /usr/local/src
git clone https://github.com/hpc/ior.git
cd ior
./bootstrap
./configure
make
sudo make install
```

### Issue: FUSE Mount Fails

```bash
# Check if FUSE is already mounted
mount | grep fuse

# Unmount if needed
sudo umount -l /home/user/fuse_test/mount

# Check FUSE process
ps aux | grep passthrough

# Kill stuck FUSE processes
pkill -9 passthrough
```

### Issue: Report Shows Unexpected Results

```bash
# Check test results files
ls -lh test_results/test_results_*.json

# Verify workload_type field is present
cat test_results/test_results_baseline.json | grep "\"workload_type\""

# Check for errors in test execution
cat test_results/logs/test_execution_baseline.log | grep ERROR
```

## Next Steps for More Workloads

To add new workloads (LAMMPS, PyTorch):

1. **Add test methods** to `test_harness.py`:
   ```python
   def run_phase1_baseline_lammps(self):
       # Run LAMMPS test
       results = self.run_lammps_config(config_file)
       test_result = TestResult(
           test_id="baseline_lammps",
           workload_type="lammps",
           ...
       )
       self.test_results.append(test_result)
   ```

2. **Add workload runner**:
   ```python
   def run_lammps_config(self, config_file: Path) -> dict:
       # Execute LAMMPS, capture output
       # Return metrics dictionary
   ```

3. **Update HTML report** (already supports 5 workloads automatically)

## References

- `ORCHESTRATION_WORKFLOW.md` - Complete 7-phase workflow
- `ORCHESTRATION_AND_REPORTING_CHANGES.md` - Implementation details
- `README.md` - Project overview
- `config/` - Phase-specific fault injection configurations