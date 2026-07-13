# Public Repository Setup Guide

This guide explains how to set up and use the `fault_injection_fuse` repository for public distribution and usage across different environments.

## Overview

The repository is designed to be portable and works across different systems without hardcoded path dependencies. All paths are configurable through environment variables or use sensible defaults.

## Quick Start

### Installation
```bash
# Clone the repository
git clone https://github.com/yourusername/fault_injection_fuse.git
cd fault_injection_fuse

# Install dependencies (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    pkg-config \
    libfuse-dev \
    libhdf5-dev \
    hdf5-tools \
    python3-h5py

# Build the FUSE module
make
```

### Run Tests
```bash
# Run complete test suite
./test_results/orchestrate_tests.sh all

# View results
xdg-open test_results/report.html
```

## Path Configuration

### Environment Variables
The framework uses portable paths with optional environment variables:

```bash
# Optional: Set custom paths for your environment
export FAULT_INJECTION_RESULTS_DIR=/home/user/test_results
export FAULT_INJECTION_MOUNT_DIR=/home/user/fuse_test/mount
```

### Default Paths
If not set, the framework uses these defaults:
- **Results**: `<project_root>/test_results`
- **Mount Point**: `/tmp/fuse_mount_test`

## Directory Structure

```
fault_injection_fuse/
├── config/
│   ├── paths.py              # Path configuration management
│   ├── args_baseline.json    # Phase 1: No faults
│   ├── args_errors.json      # Phase 2: Error injection
│   └── ...
├── test_results/             # Test scripts and utilities
│   ├── orchestrate_tests.sh  # Main orchestrator
│   ├── test_harness.py       # Test execution harness
│   └── generate_html_report.py
├── workloads/                # Test workload definitions
│   ├── hdf5_test.py
│   ├── lammps_test.py
│   └── pytorch_test.py
├── docs/                     # Documentation
└── README.md
```

## Usage Guide

### Running Complete Test Suite
```bash
# Execute all 7 testing phases
./test_results/orchestrate_tests.sh all
```

### Running Specific Phases
```bash
# Run individual phases
./test_results/orchestrate_tests.sh baseline
./test_results/orchestrate_tests.sh errors
./test_results/orchestrate_tests.sh silent_corruption
```

### Manual FUSE Testing
```bash
# Create test directories
mkdir -p /home/user/fuse_test/mount
mkdir -p /home/user/fuse_test/backing

# Mount FUSE with specific configuration
./passthrough -o modules=subdir,subdir=/home/user/fuse_test/backing \
    /home/user/fuse_test/mount

# Test with HDF5 tools
h5dump /home/user/fuse_test/mount/test.h5

# Unmount when done
sudo umount -l /home/user/fuse_test/mount
```

## Configuration

### Path Management in Python
```python
# Import path functions
from config.paths import (
    get_test_results_dir,
    get_fuse_mount_path,
    get_project_root
)

# Use portable functions
results_dir = get_test_results_dir()
mount_dir = get_fuse_mount_path()
```

### Setting Up Custom Workloads
```python
from config.paths import get_test_results_dir

# Use portable paths in your code
test_output = get_test_results_dir() / "custom_results.json"
```

## Troubleshooting

### Path Issues
**Problem**: Scripts can't find files
```bash
# Solution 1: Set environment variables
export FAULT_INJECTION_RESULTS_DIR=/your/custom/path

# Solution 2: Run from project root
cd /path/to/fault_injection_fuse
python test_results/test_harness.py
```

### FUSE Mount Issues
**Problem**: Cannot mount FUSE filesystem
```bash
# Check if already mounted
mount | grep fuse

# Force unmount if needed
sudo umount -l /home/user/fuse_test/mount

# Check FUSE process
ps aux | grep passthrough
```

### Import Errors
**Problem**: ModuleNotFoundError
```bash
# Ensure you're running from project root
cd /path/to/fault_injection_fuse

# Or add to PYTHONPATH
export PYTHONPATH=/path/to/fault_injection_fuse:$PYTHONPATH
```

## Advanced Usage

### Custom Test Directories
```bash
# Set custom results directory
export FAULT_INJECTION_RESULTS_DIR=/home/user/my_tests

# Run tests - results will be saved to custom location
./test_results/orchestrate_tests.sh all
```

### Multiple Test Runs
```bash
# Run tests with different configurations
for config in baseline errors transient; do
    ./test_results/orchestrate_tests.sh $config
done
```

## Best Practices

1. **Always use path functions** instead of hardcoded paths
2. **Set environment variables** for consistent paths across sessions
3. **Run from project root** to avoid import issues
4. **Check FUSE mounts** before starting new tests
5. **Review logs** in `test_results/logs/` for debugging

## System Requirements

- **Operating System**: Linux (with FUSE) or macOS (with macFUSE)
- **Compiler**: GCC 4.9+ or Clang
- **Python**: 3.6 or higher
- **FUSE**: 3.0 or higher
- **HDF5**: 1.10 or higher (with development headers)

## Getting Help

- **Documentation**: See `docs/` directory for detailed guides
- **Configuration**: Check `config/README.md` for parameter details
- **Examples**: Review test scripts in `test_results/`
- **Issues**: Report bugs on GitHub repository

## Next Steps

1. Review the main `README.md` for project overview
2. Check `docs/ORCHESTRATION_WORKFLOW.md` for testing phases
3. Examine `config/` for configuration examples
4. Run `./test_results/orchestrate_tests.sh all` to see it in action