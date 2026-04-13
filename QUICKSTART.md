# Quick Start Guide - HDF5 Fault Injection Testing

## Overview

This guide helps you quickly set up and run the complete HDF5 fault injection testing workflow to evaluate application robustness.

## Prerequisites

```bash
# Install required packages
sudo apt-get install -y libhdf5-dev hdf5-tools python3-h5py

# Verify Python 3 is available
python3 --version  # Should be 3.8 or higher
```

## Step 1: Initial Setup (30 seconds)

```bash
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse

# Make scripts executable
chmod +x test_results/orchestrate_tests.sh
chmod +x test_results/test_harness.py
chmod +x test_results/analyze_results.py
chmod +x test_results/generate_fault_configs.py
```

## Step 2: Run Complete Testing Workflow (30 minutes)

### Option A: Automated (Recommended)

```bash
# Run everything automatically
./test_results/orchestrate_tests.sh all

# This will:
# 1. Setup environment and build FUSE module
# 2. Start FUSE filesystem
# 3. Generate fault injection configurations
# 4. Execute all test phases
# 5. Analyze results
# 6. Generate HTML report
# 7. Cleanup and stop FUSE
```

### Option B: Manual (Step-by-Step)

```bash
# Terminal 1: Setup and start FUSE
./test_results/orchestrate_tests.sh setup
./test_results/orchestrate_tests.sh start-fuse

# Terminal 2: Generate configurations
./test_results/orchestrate_tests.sh generate-configs

# Terminal 2: Run tests
./test_results/orchestrate_tests.sh run

# Terminal 2: Analyze results
./test_results/orchestrate_tests.sh analyze

# Terminal 1: Stop FUSE (when done)
./test_results/orchestrate_tests.sh stop-fuse
```

## Step 3: Review Results

### Quick Summary
```bash
python3 test_results/analyze_results.py
```

### Detailed Analysis
```bash
# View detailed results
cat /home/anila/test_results/test_summary.json | python3 -m json.tool

# View research findings
cat /home/anila/test_results/research_findings.json | python3 -m json.tool

# Open HTML report
open /home/anila/test_results/report.html
# or
xdg-open /home/anila/test_results/report.html
```

## Test Coverage

The framework tests:

### Error Codes (from `man 2 read`)
- **EIO** (5) - I/O errors
- **EAGAIN** (11) - Resource temporarily unavailable
- **EINTR** (4) - Interrupted system call
- **ENOMEM** (12) - Out of memory
- **ENOSPC** (28) - No space left on device
- **EBADF** (9) - Bad file descriptor
- **Plus 6 more...**

### Fault Models
1. **Single Fault** - One error occurrence
2. **Repeated Faults** - Error at intervals
3. **Transient Faults** - Fail N times, then succeed
4. **Short Read/Write** - Return fewer bytes than requested
5. **Cascading Faults** - Multiple correlated errors
6. **Silent Corruption** - Data modified without indication

### Test Phases
- **Phase 1**: Baseline (no faults)
- **Phase 2**: Single error codes
- **Phase 3**: Short read/write operations
- **Phase 4**: Transient error recovery
- **Phase 5**: Cascading and repeated faults

## Understanding Results

### Key Metrics

**FIORE Score** (Failure-to-Info Ratio)
- Lower is better (0.0 = excellent, 1.0 = very poor)
- Measures: Crashes without error information

**Crash Rate**
- Percentage of tests causing application crash
- Target: < 5%

**Silent Failure Rate**
- Percentage of errors not reported to user
- Target: 0%

**Data Integrity Rate**
- Percentage of tests preserving data correctly
- Target: > 95%

**Error Detection Rate**
- Percentage of errors properly detected
- Target: > 90%

### Research Questions Answered

1. **"Application cannot handle faults well"**
   - Answered by: Crash rate, error detection rate
   - If crash rate > 20%, this is confirmed

2. **"Do they produce wrong results / ignore faults?"**
   - Answered by: Silent failure rate, data corruption rate
   - If silent failure rate > 0%, this is confirmed

3. **"Are they robust?"**
   - Answered by: FIORE score, crash rate
   - FIORE > 0.5 suggests weak robustness

4. **"When is it working?"**
   - Answered by: Error handling breakdown by error type
   - Check "by_error_code" section for details

5. **"How are short reads/writes handled?"**
   - Answered by: Short I/O test results
   - High failure rate indicates vulnerability

## Directory Structure

```
/home/anila/test_results/
├── configs/                        # Fault configurations
│   ├── test_suite_comprehensive.json
│   ├── error_eio_read.json
│   └── ...
├── logs/                           # Execution logs
│   ├── fuse.log
│   ├── test_execution.log
│   └── analysis.log
├── reports/                        # Report outputs
│   ├── test_results.json          # Raw results
│   ├── test_summary.json          # Summary statistics
│   ├── research_findings.json     # Analysis and insights
│   └── report.html                # HTML report
├── data/                          # Test data files
└── generate_fault_configs.py
└── test_harness.py
└── analyze_results.py
└── orchestrate_tests.sh
```

## Troubleshooting

### FUSE Mount Issues
```bash
# Check if already mounted
mountpoint /home/anila/fuse_test/mount

# Force unmount
sudo umount -l /home/anila/fuse_test/mount

# Check FUSE status
mount | grep fuse_test
```

### Python Import Errors
```bash
# Verify h5py is installed
python3 -c "import h5py; print(h5py.__version__)"

# If missing, install it
pip3 install h5py

# Or in virtual environment (if used)
source /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/myenv/bin/activate
pip install h5py
```

### Test Execution Errors
```bash
# Check FUSE is running
ps aux | grep passthrough

# Check test file exists
ls -la /home/anila/fuse_test/mount/

# Check permissions
ls -la /home/anila/test_results/
```

## Advanced Usage

### Run Specific Test Phase
```bash
python3 test_results/test_harness.py baseline   # Just baseline tests
python3 test_results/test_harness.py errors      # Just error code tests
python3 test_results/test_harness.py short-io    # Just short I/O tests
python3 test_results/test_harness.py transient   # Just transient error tests
```

### List Available Error Codes
```bash
python3 test_results/generate_fault_configs.py list
```

### Custom Analysis
```bash
# Import analyzer in Python
python3 << 'EOF'
from test_results.analyze_results import TestResultAnalyzer

analyzer = TestResultAnalyzer()
robustness = analyzer.calculate_robustness_metrics()
print(robustness)
EOF
```

## For Research Paper

The results provide evidence for these claims:

1. **"Application robustness assessment"**
   - FIORE score: [numerical metric]
   - Crash rate: [percentage]
   - Silent failure rate: [percentage]

2. **"Error handling effectiveness"**
   - Error detection rate by error code
   - Recovery success rate for transient errors
   - Data preservation under faults

3. **"Short I/O vulnerability"**
   - Retry rate for short operations
   - Data loss patterns
   - Recommendations for fixes

4. **"Systemic weaknesses"**
   - List from "critical_weaknesses" section
   - Impact on application reliability

5. **"Improvement priorities"**
   - List from "recommendations" section
   - Ranked by impact

## Performance Notes

- Complete test suite (all phases): ~30 minutes
- Baseline phase only: ~5 minutes
- Error code testing: ~10 minutes  
- Short I/O testing: ~8 minutes
- Transient error testing: ~5 minutes
- Analysis: ~2 minutes

## Next Steps

1. **Review Summary**: Run `orchestrate_tests.sh all` to get overview
2. **Deep Dive**: Examine JSON results for specific error codes
3. **Visualization**: Create charts from JSON data
4. **Documentation**: Reference specific findings in paper
5. **Recommendations**: Use suggestions for improvements
6. **Validation**: Retest after fixes to validate improvements

## For More Info

See:
- [TESTING_WORKFLOW.md](TESTING_WORKFLOW.md) - Complete methodology
- [README.md](README.md) - Framework overview
- Error codes: `man 2 read` and `man 2 write`
