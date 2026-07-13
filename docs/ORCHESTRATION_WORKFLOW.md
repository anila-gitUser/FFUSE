# Test Orchestration Workflow Guide

## Overview

The `orchestrate_tests.sh` script cycles through all fault injection configurations and runs complete testing across all 7 phases, providing comprehensive fault injection analysis for multiple workloads.

### Workflow Architecture
```
Setup → For each phase (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption):
            → Mount FUSE (phase-specific config)
            → Run complete test suite (all workloads)
            → Save phase-specific results
            → Stop FUSE
            ↓
         Merge all phase results
            ↓
         Analyze merged results
            ↓
         Generate report
```

---

## How It Works

### Step 1: Setup (Once)
```bash
./test_results/orchestrate_tests.sh setup
```
- Creates directories
- Builds FUSE module
- Cleans up previous mounts

### Step 2: Run All Phases (Main Workflow)
```bash
./test_results/orchestrate_tests.sh all
```

This executes the `run_all_phases()` function which:

#### Phase 1: Baseline
1. Mounts FUSE with `config/args_baseline.json` (no fault injection)
2. Runs test harness (`python3 test_harness.py all`)
3. Saves results as `test_results_baseline.json`
4. Unmounts FUSE

#### Phase 2: Errors
1. Mounts FUSE with `config/args_errors.json` (10% error rate)
2. Runs test harness
3. Saves results as `test_results_errors.json`
4. Unmounts FUSE

#### Phase 3: Short I/O
1. Mounts FUSE with `config/args_short_io.json` (configured to return fewer bytes)
2. Updates config for each test (short_read_bytes and short_write_bytes)
3. Tests partial read/write handling (short by 512, 1024, 2048, 3072 bytes)
4. Runs test harness to verify application behavior with short I/O
5. Saves results included in phase test
6. Unmounts FUSE

#### Phase 4: Transient
1. Mounts FUSE with `config/args_transient.json` (15% transient errors)
2. Runs test harness
3. Saves results as `test_results_transient.json`
4. Unmounts FUSE

#### Phase 5: Cascading
1. Mounts FUSE with `config/args_cascading.json` (multiple fault modes)
2. Runs test harness
3. Saves results as `test_results_cascading.json`
4. Unmounts FUSE

#### Phase 6: Delayed Fault Injection
1. Mounts FUSE with `config/args_delayed_injection.json` (50ms delay + 8% fail + 12% transient)
2. Runs test harness to measure latency tolerance
3. Saves results as `test_results_delayed_injection.json`
4. Unmounts FUSE
5. **Key focus:** Timeout handling, retry logic under high latency, throughput degradation

#### Phase 7: Silent Bit Corruption
1. Mounts FUSE with `config/args_silent_corruption.json` (bit-level corruption, no errors reported)
2. Runs test harness to detect data corruption
3. Saves results as `test_results_silent_corruption.json`
4. Unmounts FUSE
5. **Key focus:** Data integrity checks, checksum validation, silent failure detection

### Step 3: Merge Results
After all phases complete:
- Python script finds all `test_results_*.json` files
- Merges them into `test_results_merged.json`
- Tags each test result with its phase
- Creates metadata about phases tested

### Step 4: Analyze
```bash
./test_results/orchestrate_tests.sh analyze
```
- Analyzes the merged results
- Calculates robustness metrics (FIORE score, crash rates, etc.)
- Identifies weaknesses and strengths
- Generates `research_findings.json`

### Step 5: Report
- Generates HTML report (`report.html`)
- Creates visual dashboard with charts

### Step 6: Summary
- Prints summary of all phases
- Lists output files and locations

---

## Output Files

After running `./test_results/orchestrate_tests.sh all`, you'll have:

### Phase-Specific Results
```
test_results_baseline.json              # Phase 1: No fault injection
test_results_errors.json                # Phase 2: Error code injection (10% fail rate)
test_results_short_io.json              # Phase 3: Short read/write testing (partial I/O)
test_results_transient.json             # Phase 4: Transient error testing (15% transient)
test_results_cascading.json             # Phase 5: Multiple simultaneous faults
test_results_delayed_injection.json     # Phase 6: High-latency + fault injection (50ms delay)
test_results_silent_corruption.json     # Phase 7: Silent bit corruption (no error reporting)
```

### Merged & Analyzed Results
```
test_results_merged.json        # All phases combined with metadata
test_results.json               # Copy of merged for analysis tool compatibility
test_summary.json               # Summary statistics
research_findings.json          # Analysis with FIORE score, metrics, recommendations
report.html                     # HTML dashboard report
```

### Logs
```
logs/test_execution_baseline.log            # Execution log for Phase 1
logs/test_execution_errors.log              # Execution log for Phase 2
logs/test_execution_short_io.log            # Execution log for Phase 3
logs/test_execution_transient.log           # Execution log for Phase 4
logs/test_execution_cascading.log           # Execution log for Phase 5
logs/test_execution_delayed_injection.log   # Execution log for Phase 6
logs/test_execution_silent_corruption.log   # Execution log for Phase 7
logs/analysis.log                           # Analysis execution log
```

---

## Example: Understanding the Results

### View merged results summary
```bash
cat $FAULT_INJECTION_RESULTS_DIR (default: ./test_results)/test_results_merged.json | python3 -m json.tool | head -50
```

Shows:
```json
{
  "metadata": {
    "total_phases": 4,
    "phases_tested": ["baseline", "errors", "transient", "cascading"],
    "total_tests": 480,
    "phase_statistics": {
      "baseline": { "total": 120 },
      "errors": { "total": 120 },
      "transient": { "total": 120 },
      "cascading": { "total": 120 }
    }
  },
  "test_results": [
    { "test_id": "...", "phase": "baseline", ... },
    { "test_id": "...", "phase": "errors", ... },
    ...
  ]
}
```

### View robustness findings
```bash
cat $FAULT_INJECTION_RESULTS_DIR (default: ./test_results)/research_findings.json | python3 -m json.tool | grep -A 10 "Q3_robustness"
```

Shows:
```json
"Q3_robustness": {
  "fiore_score": 0.15,
  "assessment": "Moderate robustness - app handles most errors but crashes on some",
  "metrics": {
    "total_tests": 480,
    "crashes": 50,
    "silent_failures": 5,
    "error_detections": 425
  }
}
```

---

## Comparison: Old vs New Results

| Metric | Old (Single Config) | New (All Phases) |
|--------|-------------------|------------------|
| Configurations tested | 1 (baseline only) | 4 (baseline + 3 fault modes) |
| Total tests run | 120 | 480 (120 per phase) |
| Error handling insights | Limited | Comprehensive |
| Robustness assessment | Only under no faults | Under baseline + 3 fault scenarios |
| Phase comparison | N/A | baseline vs errors vs transient vs cascading |

---

## Manual Phase-Specific Testing

If you want to run and analyze individual phases:

```bash
# Setup once
./test_results/orchestrate_tests.sh setup

# Test baseline only
./test_results/orchestrate_tests.sh start-fuse baseline
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

# Test errors only
./test_results/orchestrate_tests.sh start-fuse errors
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

# Test delayed injection only
./test_results/orchestrate_tests.sh start-fuse delayed_injection
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

# Test silent corruption only
./test_results/orchestrate_tests.sh start-fuse silent_corruption
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

# Then analyze when done with all phases
./test_results/orchestrate_tests.sh analyze
```

---

## Key Improvements

1. **Comprehensive Testing** - Tests under 4 different fault injection scenarios
2. **Phase-Specific Results** - Can compare how app behaves under each fault mode
3. **Automated Workflow** - Single command runs all phases
4. **Result Merging** - Automatically combines results for cross-phase analysis
5. **Detailed Metrics** - FIORE score, crash rates, and robustness assessment computed across all phases
6. **Better Documentation** - Each phase clearly identified in results

---

## Troubleshooting

### Script won't run
```bash
# Make it executable
chmod +x test_results/orchestrate_tests.sh

# Run with bash directly
bash test_results/orchestrate_tests.sh all
```

### FUSE mount fails on subsequent phases
- Script automatically unmounts before each phase
- Check mount status: `mount | grep fuse_test`
- Force unmount if needed: `sudo umount -l /home/user/fuse_test/mount`

### Results not generated for a phase
- Check logs: `cat test_results/logs/test_execution_[phase].log`
- Verify config file exists: `ls config/`

### Merge script fails
- Ensure all phase result files exist: `ls test_results/test_results_*.json`
- Check analysis log: `cat test_results/logs/analysis.log`

---

## Running Your First Complete Test

```bash
cd /path/to/fault_injection_fuse

# Run complete workflow (takes ~10-15 minutes for all phases)
./test_results/orchestrate_tests.sh all

# View results
cat test_results/research_findings.json | python3 -m json.tool

# Open HTML report
xdg-open test_results/report.html
```

## Environment Setup

The framework uses portable paths with optional environment variables:

```bash
# Optional: Set custom paths for your environment
export FAULT_INJECTION_RESULTS_DIR=/home/user/test_results
export FAULT_INJECTION_MOUNT_DIR=/home/user/fuse_test/mount

# If not set, defaults will be used:
# FAULT_INJECTION_RESULTS_DIR = ./test_results
# FAULT_INJECTION_MOUNT_DIR = /tmp/fuse_mount_test
```
