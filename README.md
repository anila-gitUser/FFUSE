# FUSE HDF5 Fault Injection Framework

## Overview

A research framework that combines **FUSE (Filesystem in Userspace)** with systematic **fault injection** capabilities for HDF5 files. This project enables controlled testing of HDF5 application resilience by simulating various file system and data corruption scenarios.

## Orchestration Workflow (7-Phase Testing)

This framework implements a comprehensive 7-phase testing workflow that cycles through all fault injection configurations:

```
Setup → For each phase (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption):
            → Mount FUSE (phase-specific config)
            → Run complete test suite
            → Save phase-specific results
            → Stop FUSE
            ↓
         Merge all phase results → Analyze → Generate report
```

## Description

This project implements a FUSE passthrough filesystem that intercepts file I/O operations and injects configurable faults into HDF5 files. It's designed for researchers and developers who need to test how HDF5 applications handle corrupted, truncated, or malformed data files under controlled conditions.

**Use Cases:**
- Testing error handling in HDF5 applications
- Validating data integrity mechanisms
- Studying application behavior under I/O failures
- Benchmarking recovery strategies
- Research on fault tolerance in scientific computing

## Testing Phases

### Phase 1: Baseline (No Fault Injection)
- **Config:** `config/args_baseline.json`
- **Purpose:** Establish normal operation baseline
- **Output:** `test_results_baseline.json`
- **Focus:** Create baseline file, establish reference hash

### Phase 2: Single Error Code Injection
- **Config:** `config/args_errors.json`
- **Error Codes:** EIO (5), EAGAIN (11), EINTR (4), ENOMEM (12), ENOSPC (28)
- **Operations:** Read, Write (5×2 = 10 tests)
- **Fault Models:** Permanent Write Failure, Permanent Read Failure
- **Output:** `test_results_errors.json`

### Phase 3: Short I/O Testing
- **Config:** `config/args_short_io.json`
- **Scenarios:** Short by 512, 1024, 2048, 3072 bytes
- **Operations:** Read, Write (4×2 = 8 tests)
- **Fault Models:** Short Read, Short Write
- **Output:** `test_results_short_io.json`

### Phase 4: Transient Error Testing
- **Config:** `config/args_transient.json`
- **Error Types:** EAGAIN, EINTR
- **Retry Scenarios:** 1, 3, 5 failures before success
- **Fault Models:** Transient Error Rate (15%)
- **Output:** `test_results_transient.json`

### Phase 5: Cascading/Simultaneous Faults
- **Config:** `config/args_cascading.json`
- **Combined Faults:** 5ms delay + 15% fail + 8% transient + drop_writes + silent_corruption
- **Scenarios:** Rapid operations, Error sequences, Combined config
- **Output:** `test_results_cascading.json`

### Phase 6: Delayed Fault Injection
- **Config:** `config/args_delayed_injection.json`
- **Latency:** 50ms per operation
- **Test Scenarios:** 5s, 10s, 30s timeouts + stress test
- **Focus:** Timeout handling, retry logic, throughput
- **Output:** `test_results_delayed_injection.json`

### Phase 7: Silent Bit Corruption
- **Config:** `config/args_silent_corruption.json`
- **Fault Model:** 5% corruption probability, random 4-byte flips
- **Operations:** Read, Write, Mixed
- **Detection:** Hash comparison
- **Output:** `test_results_silent_corruption.json`

## Features

- **Current Fault Injection Capabilities:**
  - Configurable I/O operation failure rates
  - Artificial I/O delays
  - Write dropping and transient write error injection
  - Silent data corruption modes
  - Short I/O simulation (partial reads/writes)
  - Multiple simultaneous fault modes
  
- **Configurable Fault Injection:**
  - JSON-based configuration system
  - Adjustable failure rates (0-100%)
  - Transient vs. permanent fault control
  - Dynamic fault parameters
  
- **FUSE Filesystem:**
  - Transparent filesystem interception
  - Passthrough architecture for minimal overhead
  - Support for directory structures and subdir modules
  - Debuggable with GDB attachment capabilities

- **Testing Tools:**
  - HDF5 file generators (Python)
  - h5dump integration for result analysis
  - Comprehensive test scripts
  - Fault analysis utilities
  - Automated 7-phase orchestration

## Architecture

```
┌────────────────────────────────┐
│  Test Program                  │
│  (C/Python + h5dump)           │
└────────────────┬───────────────┘
                  │
                  ▼
┌────────────────────────────────┐
│  HDF5 Library                  │
│  (libhdf5 / h5py)              │
└────────────────┬───────────────┘
                  │
                  ▼
          ┌───────────────┐
          │  POSIX System │
          │  Calls        │
          │ (read,write,  │
          │  fsync, etc)  │
          └───────┬───────┘
                  │
                  ▼
┌────────────────────────────────────────┐
│  FUSE Passthrough Filesystem Layer     │
│  ┌──────────────────────────────────┐  │
│  │  xmp_read() / xmp_write()        │  │
│  │  xmp_open() / xmp_release()      │  │
│  │  (passthrough.c)                 │  │
│  │                                  │  │
│  │  ┌────────────────────────────┐  │  │
│  │  │ Fault Injection Logic      │  │  │
│  │  │ in xmp_read/write:         │  │  │
│  │  │ • delay_ms (569-572/638-642│  │  │
│  │  │ • permanent_error (575-580/│  │  │
│  │  │                      644-650)│  │  │
│  │  │ • transient_write_error    │  │  │
│  │  │   (582-590/652-658)        │  │  │
│  │  │ • drop_writes (660-665)    │  │  │
│  │  │ • silent_corruption        │  │  │
│  │  │   (667-678)                │  │  │
│  │  │ • short_io (592-610/680-699)│ │  │
│  │  └────────────────────────────┘  │  │
│  └──────────────────────────────────┘  │
└────────────────┬───────────────────────┘
                  │
                  ▼
┌────────────────────────────────┐
│  Underlying Filesystem         │
│  (ext4 / other)                │
└────────────────┬───────────────┘
                  │
                  ▼
          ┌──────────────┐
          │   Disk       │
          │   Storage    │
          └──────────────┘
```

## Prerequisites

### System Requirements
- Linux kernel with FUSE support
- GCC compiler (4.9 or later)
- FUSE 3.0 or higher development libraries
- HDF5 tools and libraries
- Python 3.6+ (for test utilities)

### Installation

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    pkg-config \
    libfuse-dev \
    libhdf5-dev \
    hdf5-tools \
    python3-h5py \
    gdb
```

**macOS:**
```bash
brew install macfuse pkg-config hdf5
pip3 install h5py
```

**Configure FUSE package path (if needed):**
```bash
export PKG_CONFIG_PATH=/path/to/fuse3.pc:$PKG_CONFIG_PATH
```

## Building

### Using Makefile
```bash
make              # Build the hdf5_test_passthrough target
make test         # Build and run tests
make clean        # Clean build artifacts
```

### Manual Build (Passthrough FUSE)
```bash
gcc -Wall -g -fdiagnostics-color=always \
    passthrough.c hdf5_fault_injector.c \
    `pkg-config fuse3 --cflags --libs` \
    -o passthrough
```

## Usage

### 1. Create Test Mount Point
```bash
mkdir -p /home/user/fuse_test/mount
mkdir -p /home/user/fuse_test/backing
```

### 2. Create Test HDF5 Files
```bash
python3 create_hdf5_file.py
```

### 3. Create Fault Injection Configuration
Create `args.json`:
```json
{
  "description": "Example fault injection configuration",
  "fault_injection": {
    "delay_ms": 50,
    "fail_rate": 10,
    "drop_writes": false,
    "permanent_write": true,
    "transient_write_error_rate": 0.05,
    "silent_corruption": false
  }
}
```

### 4. Mount the FUSE Filesystem
```bash
./passthrough -f -d -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
```

**Options:**
- `-f`: Run in foreground (useful for debugging)
- `-d`: Enable debug output
- `-o modules=subdir,subdir=PATH`: Mount backing directory at specified path

### 5. Test with h5dump
```bash
h5dump /home/user/fuse_test/mount/test.h5
```

### Unmounting
```bash
sudo umount -l /home/user/fuse_test/mount
```

## Configuration

The fault injection behavior is controlled via phase-specific JSON configuration files in the `config/` directory.

### Configuration Parameters

| Parameter | Type | Range | Description |
|-----------|------|-------|-------------|
| `fail_rate` | int | 0-100 | Percentage of operations to fail |
| `delay_ms` | int | ≥0 | Artificial I/O delay in milliseconds |
| `drop_writes` | bool | true/false | Drop write operations |
| `permanent_write` | bool | true/false | Make write errors permanent |
| `transient_write_error_rate` | float | 0.0-1.0 | Probability of transient write errors |
| `silent_corruption` | bool | true/false | Silently corrupt data without raising errors |
| `short_read_bytes` | int | ≥0 | Bytes to short reads by |
| `short_write_bytes` | int | ≥0 | Bytes to short writes by |
| `error_code` | int | 0-255 | POSIX error code to inject |

### Phase-Specific Configurations

| Phase | Config File | Key Settings |
|-------|-------------|--------------|
| baseline | config/args_baseline.json | All faults disabled |
| errors | config/args_errors.json | fail_rate: 10, dynamic error_code |
| short_io | config/args_short_io.json | short_read/write_bytes: 512/1024/2048/3072 |
| transient | config/args_transient.json | transient_write_error_rate: 0.15 |
| cascading | config/args_cascading.json | delay:5ms, fail:15%, transient:8%, drop:1, silent:true |
| delayed_injection | config/args_delayed_injection.json | delay:50ms, fail:8%, transient:12% |
| silent_corruption | config/args_silent_corruption.json | delay:2ms, silent_corruption:true |

## Project Structure

```
fault_injection_fuse/
├── passthrough.c              # Main FUSE filesystem implementation
├── passthrough_helpers.h      # Helper functions for FUSE operations
├── hdf5_fault_injector.c      # Fault injection logic
├── hdf5_fault_injector.h      # Fault injector API
├── hdf5_test_passthrough.c    # HDF5-specific passthrough testing
├── hdf5_error_analyzer.c      # Error analysis utilities
├── Makefile                   # Build configuration
├── config/                    # Phase-specific configurations
│   ├── args_baseline.json     # Phase 1: No faults
│   ├── args_errors.json       # Phase 2: Error injection
│   ├── args_short_io.json     # Phase 3: Short I/O
│   ├── args_transient.json    # Phase 4: Transient errors
│   ├── args_cascading.json    # Phase 5: Simultaneous faults
│   ├── args_delayed_injection.json  # Phase 6: High latency
│   ├── args_silent_corruption.json  # Phase 7: Silent corruption
│   └── README.md              # Configuration reference
│
├── test_results/              # Testing framework
│   ├── orchestrate_tests.sh   # Main orchestrator (7-phase workflow)
│   ├── test_harness.py        # Test execution harness
│   ├── generate_html_report.py # HTML report generator (updated)
│   ├── analyze_results.py     # Results analysis
│   └── generate_fault_configs.py # Configuration generator
│
├── ORCHESTRATION_WORKFLOW.md  # Main workflow specification
├── test_phases_diagram.md     # Visual phase diagram
└── README.md                  # This file
```

## Usage

### Complete Automated Workflow (Recommended)

Run all 7 phases with a single command:

```bash
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse
./test_results/orchestrate_tests.sh all
```

This will:
1. Setup environment and build FUSE module
2. Cycle through all 7 phases
3. Mount FUSE with phase-specific config
4. Run complete test suite
5. Save phase-specific results
6. Merge all results
7. Analyze and generate report

### Manual Phase-Specific Testing

```bash
# Setup
./test_results/orchestrate_tests.sh setup

# Test individual phases
./test_results/orchestrate_tests.sh start-fuse baseline
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

./test_results/orchestrate_tests.sh start-fuse errors
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse

# ... repeat for other phases ...

# Analyze results
./test_results/orchestrate_tests.sh analyze
```

### Examples

#### Example 1: Baseline Testing (No faults)
```bash
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# Config: config/args_baseline.json (fault injection disabled)
h5dump /home/anila/fuse_test/mount/test.h5
```

#### Example 2: Error Code Injection
```bash
# Config: config/args_errors.json
# fail_rate: 10, error_code dynamically set (5, 11, 4, 12, 28)
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
h5dump /home/anila/fuse_test/mount/test.h5  # Will inject EIO, EAGAIN, etc.
```

#### Example 3: Short I/O Testing
```bash
# Config: config/args_short_io.json
# short_read_bytes: 1024, short_write_bytes: 1024
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# Read operations will return 1024 fewer bytes than requested
```

#### Example 4: Transient Error Testing
```bash
# Config: config/args_transient.json
# transient_write_error_rate: 0.15 (15% probability)
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# 15% of operations will experience transient errors
```

#### Example 5: Cascading Faults
```bash
# Config: config/args_cascading.json
# delay_ms: 5, fail_rate: 15, transient_write_error_rate: 0.08
# drop_writes: 1, silent_corruption: true
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# All fault models combined simultaneously
```

#### Example 6: High Latency + Faults
```bash
# Config: config/args_delayed_injection.json
# delay_ms: 50, fail_rate: 8, transient_write_error_rate: 0.12
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# 50ms delay per operation + faults
```

#### Example 7: Silent Corruption
```bash
# Config: config/args_silent_corruption.json
# delay_ms: 2, silent_corruption: true
./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing \
    /home/anila/fuse_test/mount
# Data will be silently corrupted without error reporting
```

## Debugging

### Enable Debug Output
Run FUSE in foreground with debug flag:
```bash
./passthrough -f -d /mnt/test
```

### Attach GDB to Running Process
```bash
gdb -p $(pgrep -f 'passthrough.*fuse_test/mount')
```

### View System Logs
```bash
sudo dmesg | tail -20
```

### Check FUSE Mount Status
```bash
mount | grep fuse
df -h | grep fuse
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "fuse: unknown option" | Update FUSE library or check module options syntax |
| "Permission denied" mounting | May require sudo depending on FUSE configuration |
| "pkg-config: command not found" | Install pkg-config: `sudo apt-get install pkg-config` |
| HDF5 file not found | Ensure backing directory path exists and contains HDF5 files |
| Fault injection not triggering | Check args.json configuration is being loaded; verify fail_rate > 0 |

## Testing

### Complete Test Suite

Run all 7 phases automatically:
```bash
./test_results/orchestrate_tests.sh all
```

### Phase-Specific Testing

```bash
# Baseline phase only
python3 test_results/test_harness.py baseline

# Error injection phase only
python3 test_results/test_harness.py errors

# Short I/O phase only
python3 test_results/test_harness.py short-io

# Transient error phase only
python3 test_results/test_harness.py transient

# All phases
python3 test_results/test_harness.py all
```

### Results Analysis

After testing completes:
```bash
# View summary
cat /home/anila/test_results/test_summary.json | python3 -m json.tool

# View detailed findings
cat /home/anila/test_results/research_findings.json | python3 -m json.tool

# View merged results
cat /home/anila/test_results/test_results_merged.json | python3 -m json.tool

# Open HTML report
xdg-open /home/anila/test_results/report.html
```

## Performance Considerations

- FUSE introduces ~10-30% I/O overhead compared to direct filesystem access
- Fault injection with high fail rates may cause significant latency
- Artificial delays (`delay_ms`) are cumulative with real filesystem operations
- Consider using tmpfs for backing store in high-throughput scenarios

## Contributing

Contributions are welcome! Areas for improvement:
- Additional fault types (network-level errors, timing violations)
- Performance optimizations
- Extended HDF5 coverage and edge cases
- Additional language bindings (Python, Go)

## Roadmap / Future Milestones

### Planned Features
- **Fault Type Selection** (`fault_type` parameter): Enable selective fault injection for signature corruption, header corruption, file truncation, and targeted data corruption
- **Advanced Corruption Patterns**: Byte-level corruption targeting specific data structures
- **Performance Profiling**: Built-in metrics for fault injection overhead
- **Configuration Validation**: Schema validation for args.json configuration files

## License

This project includes code from FUSE examples. See individual files for license information.

## References

- [FUSE Documentation](https://github.com/libfuse/libfuse)
- [HDF5 Official Site](https://www.hdfgroup.org/solutions/hdf5/)
- [h5dump Manual](https://support.hdfgroup.org/HDF5/doc/tools.html)

## Output Files

After running the complete workflow, you'll have:

### Phase-Specific Results
- `test_results_baseline.json` - Phase 1 results
- `test_results_errors.json` - Phase 2 results
- `test_results_short_io.json` - Phase 3 results
- `test_results_transient.json` - Phase 4 results
- `test_results_cascading.json` - Phase 5 results
- `test_results_delayed_injection.json` - Phase 6 results
- `test_results_silent_corruption.json` - Phase 7 results

### Merged Results
- `test_results_merged.json` - All phases combined with metadata
- `test_summary.json` - Summary statistics
- `research_findings.json` - Analysis with FIORE score, metrics, recommendations
- `report.html` - HTML dashboard report (updated for 7-phase workflow)

### Logs
- `logs/test_execution_[phase].log` - Execution log for each phase
- `logs/analysis.log` - Analysis execution log

## Robustness Metrics

The framework provides quantified metrics for HDF5 application robustness:

| Metric | Definition | Target Range |
|--------|-----------|--------------|
| FIORE Score | Failure-to-Information Ratio | < 0.2 (Excellent) |
| Crash Rate | Percentage of tests causing crash | < 5% (acceptable) |
| Silent Failure Rate | Percentage of errors not reported | 0% (critical) |
| Error Detection Rate | Percentage of errors detected | > 90% (good) |
| Data Integrity Rate | Percentage of tests preserving data | > 95% (acceptable) |

## Documentation

- `ORCHESTRATION_WORKFLOW.md` - Complete 7-phase workflow specification
- `test_phases_diagram.md` - Visual diagram of all test phases
- `config/README.md` - Configuration reference guide

## Next Steps

For detailed instructions, see:
1. `ORCHESTRATION_WORKFLOW.md` - Complete workflow documentation
2. `test_phases_diagram.md` - Phase-by-phase overview
3. `config/README.md` - Configuration parameters reference

## Project Status

Active development for PhD research.

## Future Enhancements
### Potential Additions
1. **GPU-AI Workloads**: CUDA-aware fault injection reports
2. **Distributed Training**: Multi-GPU/stage fault scenarios
3. **Model Comparison**: ResNet-101, EfficientNet, etc.
4. **Training Metrics**: Loss curves, training time under faults
5. **Checkpoint Analysis**: Model state verification details
