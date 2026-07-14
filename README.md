# FUSE Fault Injection Framework for Scientific Computing

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.6+](https://img.shields.io/badge/python-3.6+-blue.svg)](https://www.python.org/downloads/release/python-360/)
[![FUSE 3.0+](https://img.shields.io/badge/FUSE-3.0+-green.svg)](https://github.com/libfuse/libfuse)

## Overview

A research framework that combines **FUSE (Filesystem in Userspace)** with systematic **fault injection** capabilities for scientific computing applications. This project enables controlled testing of application resilience by simulating various file system and data corruption scenarios for **LAMMPS** molecular dynamics simulations and **ResNet-50** deep learning model training.

**Key Features:**
- 🔧 **7-Phase Testing Workflow**: Comprehensive fault injection scenarios
- 📊 **Multi-Workload Support**: LAMMPS molecular dynamics, ResNet-50 deep learning
- 📈 **Quantified Robustness Metrics**: FIORE score, crash rates, detection rates
- 🎯 **Silent Corruption Detection**: Hash-based integrity verification
- 🚀 **Automated Orchestration**: Single-command test execution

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

This project implements a FUSE passthrough filesystem that intercepts file I/O operations and injects configurable faults into scientific computing applications. It's designed for researchers and developers who need to test how applications handle corrupted, truncated, or malformed data files under controlled conditions.

**Support Applications:**
- **LAMMPS**: Molecular dynamics simulation checkpoint I/O
- **ResNet-50**: Deep learning model training checkpoint I/O

**Use Cases:**
- Testing error handling in scientific computing applications
- Validating data integrity mechanisms
- Studying application behavior under I/O failures
- Benchmarking recovery strategies
- Research on fault tolerance in HPC and deep learning

## Testing Phases

### Phase 1: Baseline (No Fault Injection)
- **Config:** `config/args_baseline.json`
- **Purpose:** Establish normal operation baseline
- **Output:** `test_results_baseline.json`
- **Focus:** Create baseline checkpoints, establish reference hashes

### Phase 2: Single Error Code Injection
- **Config:** `config/args_errors.json`
- **Error Codes:** EIO (5), EAGAIN (11), EINTR (4), ENOMEM (12), ENOSPC (28)
- **Workloads:** LAMMPS, ResNet-50 (5 error codes × 2 workloads = 10 tests)
- **Fault Models:** Permanent Write Failure, Permanent Read Failure
- **Output:** `test_results_errors.json`

### Phase 3: Short I/O Testing
- **Config:** `config/args_short_io.json`
- **Scenarios:** Short by 512, 1024, 2048, 3072 bytes
- **Workloads:** LAMMPS, ResNet-50 (4 variants × 2 workloads = 8 tests)
- **Fault Models:** Short Read, Short Write
- **Output:** `test_results_short_io.json`

### Phase 4: Transient Error Testing
- **Config:** `config/args_transient.json`
- **Error Types:** EAGAIN, EINTR
- **Retry Scenarios:** 1, 3, 5 failures before success
- **Workloads:** LAMMPS, ResNet-50 (2 error types × 3 retry scenarios = 6 tests)
- **Fault Models:** Transient Error Rate (15%)
- **Output:** `test_results_transient.json`

### Phase 5: Cascading/Simultaneous Faults
- **Config:** `config/args_cascading.json`
- **Combined Faults:** 5ms delay + 15% fail + 8% transient + drop_writes + silent_corruption
- **Scenarios:** Rapid operations, Error sequences, Combined config
- **Workloads:** LAMMPS, ResNet-50 (3-10 tests)
- **Output:** `test_results_cascading.json`

### Phase 6: Delayed Fault Injection
- **Config:** `config/args_delayed_injection.json`
- **Latency:** 50ms per operation
- **Test Scenarios:** 5s, 10s, 30s timeouts + stress test
- **Workloads:** LAMMPS, ResNet-50 (4 tests)
- **Focus:** Timeout handling, retry logic, throughput
- **Output:** `test_results_delayed_injection.json`

### Phase 7: Silent Bit Corruption
- **Config:** `config/args_silent_corruption.json`
- **Fault Model:** 5% corruption probability, random 4-byte flips
- **Workloads:** LAMMPS, ResNet-50 (3 tests)
- **Detection:** Hash comparison against baseline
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
  - LAMMPS molecular dynamics workload
  - ResNet-50 deep learning workload
  - Comprehensive test scripts
  - Fault analysis utilities
  - Automated 7-phase orchestration

## Architecture

```
┌────────────────────────────────┐
│  Scientific Applications      │
│  LAMMPS (MD) │ ResNet-50 (DL) │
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
│  │  │ • delay_ms                  │  │  │
│  │  │ • permanent_error           │  │  │
│  │  │ • transient_write_error     │  │  │
│  │  │ • drop_writes               │  │  │
│  │  │ • silent_corruption         │  │  │
│  │  │ • short_io                  │  │  │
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

## Quick Start

### Installation

**Ubuntu/Debian:**
```bash
# Clone repository
git clone https://github.com/yourusername/fault_injection_fuse.git
cd fault_injection_fuse

# Install dependencies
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

### Build & Run Tests
```bash
# Build FUSE module
make

# Run complete 7-phase test suite
./test_results/orchestrate_tests.sh all

# View results
xdg-open test_results/report.html
```

## Prerequisites

### System Requirements
- Linux kernel with FUSE support (or macOS with macFUSE)
- GCC compiler (4.9 or later)
- FUSE 3.0 or higher development libraries
- LAMMPS (for molecular dynamics workloads)
- PyTorch (for ResNet-50 workloads)
- Python 3.6+ (for test utilities)

### Environment Configuration (Optional)
The framework uses portable paths with optional environment variables:

```bash
# Optional: Set custom paths
export FAULT_INJECTION_RESULTS_DIR=/custom/path/results
export FAULT_INJECTION_MOUNT_DIR=/tmp/fuse_mount_test
```

## Building

### Using Makefile
```bash
make              # Build the FUSE passthrough module
make test         # Build and run tests
make clean        # Clean build artifacts
```

### Manual Build
```bash
gcc -Wall -g -fdiagnostics-color=always \
    passthrough.c hdf5_fault_injector.c \
    `pkg-config fuse3 --cflags --libs` \
    -o passthrough
```

## Usage

### Full Automated Workflow (Recommended)
```bash
# Run all 7 phases with automated analysis
./test_results/orchestrate_tests.sh all
```

This executes:
1. **Phase 1**: Baseline (no faults)
2. **Phase 2**: Error code injection 
3. **Phase 3**: Short I/O testing
4. **Phase 4**: Transient error testing
5. **Phase 5**: Cascading/simultaneous faults
6. **Phase 6**: High latency + faults
7. **Phase 7**: Silent bit corruption

### Manual Phase Testing
```bash
# Setup environment
./test_results/orchestrate_tests.sh setup

# Run specific phases
./test_results/orchestrate_tests.sh baseline
./test_results/orchestrate_tests.sh errors
./test_results/orchestrate_tests.sh silent_corruption

# Analyze results
./test_results/orchestrate_tests.sh analyze
```

### Running Workload Tests
```bash
# Test with LAMMPS and ResNet-50 workloads
python3 test_results/test_harness.py all

# Generate comprehensive HTML report
python3 test_results/generate_html_report.py
```

### Advanced Usage
```bash
# Example: Mount FUSE filesystem manually
mkdir -p /home/user/fuse_test/mount
mkdir -p /home/user/fuse_test/backing

./passthrough -f -d -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount

# Test LAMMPS workload
python3 workloads/lammps_helper.py

# Test ResNet-50 workload
python3 workloads/resnet_train.py

# Unmount when done
sudo umount -l /home/user/fuse_test/mount
```

## Configuration

### Fault Injection Parameters

| Parameter | Type | Range | Description |
|-----------|------|-------|-------------|
| `fail_rate` | int | 0-100 | Percentage of operations to fail |
| `delay_ms` | int | ≥0 | Artificial I/O delay in milliseconds |
| `drop_writes` | bool | true/false | Drop write operations |
| `silent_corruption` | bool | true/false | Silently corrupt data without errors |
| `corruption_rate` | float | 0.0-1.0 | Probability of bit corruption |
| `transient_write_error_rate` | float | 0.0-1.0 | Probability of transient errors |

### Example Configuration
```json
{
  "description": "Example fault injection configuration",
  "fault_injection": {
    "delay_ms": 50,
    "fail_rate": 10,
    "drop_writes": false,
    "silent_corruption": false,
    "corruption_rate": 0.001
  }
}
```

## Testing Phases Overview

### Phase 1: Baseline
- **Purpose**: Establish normal operation baseline
- **Configuration**: No fault injection
- **Output**: Reference metrics and hashes

### Phase 2: Error Code Injection
- **Purpose**: Test error handling with POSIX error codes
- **Faults**: EIO, EAGAIN, EINTR, ENOMEM, ENOSPC
- **Focus**: Application crash behavior

### Phase 3: Short I/O Testing
- **Purpose**: Test partial read/write handling
- **Faults**: Short by 512, 1024, 2048, 3072 bytes
- **Focus**: Retry logic and data loss

### Phase 4: Transient Error Testing
- **Purpose**: Test recovery from temporary failures
- **Faults**: 15% transient error rate
- **Focus**: Retry mechanisms

### Phase 5: Cascading/Simultaneous Faults
- **Purpose**: Test behavior under multiple fault types
- **Faults**: Combined delay, failures, corruption
- **Focus**: System robustness under stress

### Phase 6: High Latency + Faults
- **Purpose**: Test timeout handling with increased latency
- **Faults**: 50ms delay + 8% failure rate
- **Focus**: Timeout and retry logic

### Phase 7: Silent Bit Corruption
- **Purpose**: Detect data corruption without error reporting
- **Faults**: 5% silent corruption rate
- **Focus**: Data integrity and checksum validation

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
├── passthrough.c                 # FUSE filesystem with fault injection
├── passthrough_helpers.h         # FUSE helper functions
├── hdf5_fault_injector.c         # Fault injection logic
├── hdf5_fault_injector.h         # Fault injector API
├── Makefile                      # Build configuration
│
├── config/                       # Fault injection configurations
│   ├── paths.py                  # Portable path management
│   ├── args_baseline.json        # Phase 1: No faults
│   ├── args_errors.json          # Phase 2: Error injection
│   ├── args_short_io.json        # Phase 3: Short I/O
│   ├── args_transient.json       # Phase 4: Transient errors
│   ├── args_cascading.json       # Phase 5: Simultaneous faults
│   ├── args_delayed_injection.json # Phase 6: High latency
│   ├── args_silent_corruption.json # Phase 7: Silent corruption
│   └── README.md                 # Configuration reference
│
├── test_results/                 # Testing framework
│   ├── orchestrate_tests.sh      # Main orchestrator (7-phase workflow)
│   ├── test_harness.py           # Test execution harness
│   ├── generate_html_report.py   # HTML report generator
│   ├── analyze_results.py        # Results analysis
│   └── generate_fault_configs.py # Configuration generator
│
├── workloads/                    # Workload definitions
│   ├── lammps_helper.py          # LAMMPS molecular dynamics
│   ├── lammps_input.lj           # LAMMPS input template
│   ├── resnet_train.py           # ResNet-50 training script
│   ├── resnet_helper.py          # ResNet-50 helper functions
│   └── README.md                 # Workload documentation
│
└── docs/                         # Documentation
    ├── ORCHESTRATION_WORKFLOW.md # Complete workflow guide
    ├── ENVIRONMENT_SETUP.md      # Environment configuration
    ├── test_phases_diagram.md    # Visual phase overview
    ├── RUNNING_MULTI_WORKLOAD_TESTS.md # Workload testing
    └── SILENT_CORRUPTION_DETECTION.md # Corruption detection
```

## Usage

### Complete Automated Workflow (Recommended)

Run all 7 phases with a single command:

```bash
cd /path/to/fault_injection_fuse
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
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# Config: config/args_baseline.json (fault injection disabled)
python3 workloads/lammps_helper.py
```

#### Example 2: Error Code Injection
```bash
# Config: config/args_errors.json
# fail_rate: 10, error_code dynamically set (5, 11, 4, 12, 28)
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
python3 workloads/resnet_train.py  # Test with EIO, EAGAIN, etc.
```

#### Example 3: Short I/O Testing
```bash
# Config: config/args_short_io.json
# short_read_bytes: 1024, short_write_bytes: 1024
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# Read operations will return 1024 fewer bytes than requested
```

#### Example 4: Transient Error Testing
```bash
# Config: config/args_transient.json
# transient_write_error_rate: 0.15 (15% probability)
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# 15% of operations will experience transient errors
```

#### Example 5: Cascading Faults
```bash
# Config: config/args_cascading.json
# delay_ms: 5, fail_rate: 15, transient_write_error_rate: 0.08
# drop_writes: 1, silent_corruption: true
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# All fault models combined simultaneously
```

#### Example 6: High Latency + Faults
```bash
# Config: config/args_delayed_injection.json
# delay_ms: 50, fail_rate: 8, transient_write_error_rate: 0.12
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# 50ms delay per operation + faults
```

#### Example 7: Silent Corruption
```bash
# Config: config/args_silent_corruption.json
# delay_ms: 2, silent_corruption: true
./passthrough -f -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount
# Data will be silently corrupted without error reporting
```

## Debugging

### Enable Debug Output
Run FUSE in foreground with debug flag:
```bash
./passthrough -f -d /home/user/fuse_test/mount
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
| Workload files not found | Ensure backing directory path exists and contains checkpoint files |
| Fault injection not triggering | Check config files are being loaded; verify fail_rate > 0 |
| Path not found errors | Set `FAULT_INJECTION_RESULTS_DIR` environment variable |
| LAMMPS not found | Install LAMMPS: `sudo apt-get install lammps` |
| PyTorch not available | Install PyTorch: `pip3 install torch torchvision` |

## Testing

### Complete Test Suite
```bash
# Run all 7 phases automatically
./test_results/orchestrate_tests.sh all
```

### Phase-Specific Testing
```bash
# Baseline phase only
python3 test_results/test_harness.py baseline

# Error injection phase only
python3 test_results/test_harness.py errors

# Silent corruption phase only
python3 test_results/test_harness.py silent_corruption

# All phases
python3 test_results/test_harness.py all
```

### Results Analysis
```bash
# View summary
cat test_results/test_summary.json | python3 -m json.tool

# View detailed findings
cat test_results/research_findings.json | python3 -m json.tool

# View merged results
cat test_results/test_results_merged.json | python3 -m json.tool

# Open HTML report
xdg-open test_results/report.html
```

## Output Files

### Phase-Specific Results
- `test_results_baseline.json` - Phase 1: No fault injection
- `test_results_errors.json` - Phase 2: Error code injection
- `test_results_short_io.json` - Phase 3: Short I/O testing
- `test_results_transient.json` - Phase 4: Transient error testing
- `test_results_cascading.json` - Phase 5: Combined fault types
- `test_results_delayed_injection.json` - Phase 6: High latency + faults
- `test_results_silent_corruption.json` - Phase 7: Silent bit corruption

### Merged Results & Analysis
- `test_results_merged.json` - All phases combined with metadata
- `test_summary.json` - Summary statistics across all phases
- `research_findings.json` - Comprehensive analysis with FIORE score
- `report.html` - Interactive HTML dashboard report
- `baseline_hashes.json` - Reference hashes for corruption detection

### Logs
- `logs/test_execution_[phase].log` - Detailed execution logs per phase
- `logs/fuse.log` - FUSE filesystem debug output
- `logs/analysis.log` - Analysis execution logs

## Robustness Metrics

| Metric | Definition | Target Range | Interpretation |
|--------|-----------|--------------|----------------|
| **FIORE Score** | Failure-to-Information Ratio | < 0.2 (Excellent) | Lower is better - failures provide useful information |
| **Crash Rate** | Percentage of tests causing crash | < 5% (acceptable) | Application stability under fault conditions |
| **Silent Failure Rate** | Undetected errors / total tests | 0% (critical) | Most dangerous - errors that go undetected |
| **Error Detection Rate** | Properly detected errors / total | > 90% (good) | Application error handling effectiveness |
| **Data Integrity Rate** | Tests preserving data correctly | > 95% (acceptable) | Data protection mechanisms |

## Performance Considerations

- **FUSE Overhead**: ~10-30% I/O overhead compared to direct filesystem access
- **Fault Impact**: High fail rates may cause significant latency during testing
- **Delay Accumulation**: Artificial delays (`delay_ms`) are cumulative with real operations
- **Optimization**: Consider using tmpfs for backing store in high-throughput scenarios
- **Typical Runtime**: Complete 7-phase test suite ~10-15 minutes

## Contributing

Contributions are welcome! Areas for improvement:
- Additional fault types (network-level errors, timing violations)
- Performance optimizations
- Extended workload coverage and edge cases
- Additional language bindings (Python, Go, Rust)
- Enhanced visualization and reporting

## Documentation

### Essential User Guides
- **[ORCHESTRATION_WORKFLOW.md](docs/ORCHESTRATION_WORKFLOW.md)** - Complete 7-phase workflow specification
- **[PUBLIC_SETUP_GUIDE.md](docs/PUBLIC_SETUP_GUIDE.md)** - Public repository setup instructions
- **[ENVIRONMENT_SETUP.md](docs/ENVIRONMENT_SETUP.md)** - Environment variable configuration
- **[RUNNING_MULTI_WORKLOAD_TESTS.md](docs/RUNNING_MULTI_WORKLOAD_TESTS.md)** - Multi-workload testing guide
- **[SILENT_CORRUPTION_DETECTION.md](docs/SILENT_CORRUPTION_DETECTION.md)** - Silent corruption detection mechanisms
- **[test_phases_diagram.md](docs/test_phases_diagram.md)** - Visual diagram of all test phases

### Configuration Reference
- **[config/README.md](config/README.md)** - Detailed parameter descriptions

## License

This project includes code from FUSE examples. See individual files for license information.

## References

- **[FUSE Documentation](https://github.com/libfuse/libfuse)** - Filesystem in Userspace
- **[LAMMPS Molecular Dynamics](https://https://www.lammps.org/)** - Large-scale Atomic/Molecular Massively Parallel Simulator
- **[PyTorch Documentation](https://pytorch.org/docs/stable/index.html)** - Deep learning framework
- **[ResNet-50 Architecture](https://arxiv.org/abs/1512.03385)** - Deep residual networks

## Citation

If you use this framework in your research, please cite:

```bibtex
@software{fault_injection_fuse,
  title={FUSE Fault Injection Framework},
  author={Anila Ghazanfar, Julian M. Kunkel},
  year={2026},
  url={https://github.com/yourusername/fault_injection_fuse},
  note={A comprehensive fault injection testing framework for HPC & AI applications}
}
```

## Acknowledgments

This framework was developed for PhD research on fault tolerance in scientific computing applications. It builds upon:
- libfuse (FUSE - Filesystem in Userspace)
- HDF5 Group (Hierarchical Data Format)
- The open-source scientific computing community

## Status

✅ **Active Development** - Ready for research use and community feedback

## Contact & Support

- **Issues**: Report bugs and feature requests on GitHub
- **Discussions**: Use GitHub Discussions for questions and ideas
- **Documentation**: Check comprehensive guides in `docs/` directory

---

**Quick Reference:**
```bash
# One command to run everything
./test_results/orchestrate_tests.sh all

# Explore results
xdg-open test_results/report.html
```
