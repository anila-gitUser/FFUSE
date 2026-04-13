# FUSE Fault Injection Configuration Guide

All phase-specific configuration files are now organized in the `config/` folder.

## What Was Created

### Configuration Files
- **config/args_baseline.json** - No fault injection (baseline testing)
- **config/args_errors.json** - Single error code injection (Phase 2)
- **config/args_transient.json** - Transient error testing (Phase 4)
- **config/args_cascading.json** - Multiple simultaneous faults (Phase 5+)

### Documentation
- **config/README.md** - Detailed configuration reference

## How orchestrate_tests.sh Uses Them

The updated script automatically loads the correct configuration:

```bash
# When you run:
./test_results/orchestrate_tests.sh start-fuse baseline
# It loads: config/args_baseline.json

./test_results/orchestrate_tests.sh start-fuse errors
# It loads: config/args_errors.json

./test_results/orchestrate_tests.sh start-fuse transient
# It loads: config/args_transient.json

./test_results/orchestrate_tests.sh start-fuse cascading
# It loads: config/args_cascading.json
```

## Configuration Parameters Explained

| Parameter | Range | Meaning |
|-----------|-------|---------|
| **delay_ms** | 0-1000ms | Artificial I/O delay (tests behavior under slow I/O) |
| **fail_rate** | 0-100% | Percentage of operations that return permanent errors |
| **transient_write_error_rate** | 0.0-1.0 | Probability of transient failures (fail then succeed) |
| **permanent_write** | true/false | Whether write errors are permanent (vs recoverable) |
| **drop_writes** | 0 or 1 | If 1, some writes silently fail without error |
| **silent_corruption** | true/false | If true, data may be corrupted without reporting error |

## Phase Breakdown

### Baseline (args_baseline.json)
- All fault injection **disabled**
- Tests normal I/O performance
- Establishes baseline metrics
- **Key metric:** Crash rate should be 0%

### Error Codes (args_errors.json)  
- 10% of operations return permanent errors (fail_rate: 10)
- Tests single error code handling
- **Key metric:** Error detection rate, crash rate
- **What it tests:** Can app handle EIO, EAGAIN, ENOMEM, etc?

### Transient (args_transient.json)
- 15% of writes experienced transient failures
- Errors are recoverable (permanent_write: false)
- Tests retry logic
- **Key metric:** Retry success rate
- **What it tests:** Does app correctly retry after EINTR/EAGAIN?

### Cascading (args_cascading.json)
- Multiple simultaneous fault modes enabled
- 15% fail_rate + 8% transient_rate + 5ms delay + corruption
- **Key metric:** FIORE score, robustness under stress
- **What it tests:** App behavior under heavy fault conditions

## Running Tests with Specific Configs

### Manual Phase Testing
```bash
# Test each phase individually with its config
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse

# Setup once
./test_results/orchestrate_tests.sh setup

# Phase 1: Baseline
./test_results/orchestrate_tests.sh start-fuse baseline
# Run your tests...
./test_results/orchestrate_tests.sh stop-fuse

# Phase 2: Errors  
./test_results/orchestrate_tests.sh start-fuse errors
# Run your tests...
./test_results/orchestrate_tests.sh stop-fuse

# And so on...
```

### Or Use the Automated Workflow
```bash
# This uses baseline config for complete testing
./test_results/orchestrate_tests.sh all
```

## Creating Custom Configurations

To add a new configuration:

1. Copy an existing config:
   ```bash
   cp config/args_baseline.json config/args_custom.json
   ```

2. Edit the fault_injection parameters:
   ```json
   {
     "fault_injection": {
       "delay_ms": 10,
       "fail_rate": 5,
       "transient_write_error_rate": 0.2,
       "permanent_write": false,
       "drop_writes": 0,
       "silent_corruption": false
     }
   }
   ```

3. Use it with:
   ```bash
   ./test_results/orchestrate_tests.sh start-fuse custom
   ```

   (The script will automatically look for config/args_custom.json)

## File Locations

```
fault_injection_fuse/
├── config/                          ← Configuration folder
│   ├── args_baseline.json          ← Phase 1 config
│   ├── args_errors.json            ← Phase 2 config  
│   ├── args_transient.json         ← Phase 4 config
│   ├── args_cascading.json         ← Phase 5+ config
│   └── README.md                   ← Detailed reference
│
├── args.json                        ← Active config (copied from config/ at runtime)
├── test_results/
│   ├── orchestrate_tests.sh        ← Updated to use config/ folder
│   ├── test_harness.py
│   ├── analyze_results.py
│   └── generate_fault_configs.py
│
└── passthrough                      ← FUSE binary that reads args.json
```

## Next Steps

1. **Review the configs** - Check `config/README.md` for detailed parameter meanings
2. **Run baseline testing** - Verify `orchestrate_tests.sh all` works without errors
3. **Experiment** - Create custom configs to test specific scenarios
4. **Automate** - Modify orchestrate_tests.sh to cycle through phases automatically

> The configurations are now centralized and easy to modify for future enhancements!

## Other Info
all parameters are included and being tested! Here's which phase exercises each:

![alt text](image.png)