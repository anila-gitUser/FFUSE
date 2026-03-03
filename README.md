# FUSE HDF5 Fault Injection Framework

## Overview

A research framework that combines **FUSE (Filesystem in Userspace)** with systematic **fault injection** capabilities for HDF5 files. This project enables controlled testing of HDF5 application resilience by simulating various file system and data corruption scenarios.

## Description

This project implements a FUSE passthrough filesystem that intercepts file I/O operations and injects configurable faults into HDF5 files. It's designed for researchers and developers who need to test how HDF5 applications handle corrupted, truncated, or malformed data files under controlled conditions.

**Use Cases:**
- Testing error handling in HDF5 applications
- Validating data integrity mechanisms
- Studying application behavior under I/O failures
- Benchmarking recovery strategies
- Research on fault tolerance in scientific computing



## Features

- **Current Fault Injection Capabilities:**
  - Configurable I/O operation failure rates
  - Artificial I/O delays
  - Write dropping and transient write error injection
  - Silent data corruption modes
  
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
│  │  │ in xmp_write():            │  │  │
│  │  │ • fail_rate                │  │  │
│  │  │ • delay_ms                 │  │  │
│  │  │ • transient_write_errors   │  │  │
│  │  │ • drop_writes              │  │  │
│  │  │ • silent_corruption        │  │  │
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

The fault injection behavior is controlled via JSON configuration files. Supported parameters:

| Parameter | Type | Range | Description |
|-----------|------|-------|-------------|
| `fail_rate` | int | 0-100 | Percentage of operations to fail |
| `delay_ms` | int | ≥0 | Artificial I/O delay in milliseconds |
| `drop_writes` | bool | true/false | Drop write operations |
| `permanent_write` | bool | true/false | Make write errors permanent |
| `transient_write_error_rate` | float | 0.0-1.0 | Probability of transient write errors |
| `silent_corruption` | bool | true/false | Silently corrupt data without raising errors |

## Project Structure

```
.
├── passthrough.c              # Main FUSE filesystem implementation
├── passthrough_helpers.h      # Helper functions for FUSE operations
├── hdf5_fault_injector.c      # Fault injection logic
├── hdf5_fault_injector.h      # Fault injector API
├── hdf5_error_analyzer.c      # Error analysis utilities
├── create_hdf5_file.py        # HDF5 test file generator
├── fault_injector.py          # Python fault injection utilities
├── test_h5dump_faults.sh      # HDF5 testing script
├── Makefile                   # Build configuration
├── args.json                  # Fault injection configuration
└── README.md                  # This file
```

## Examples

### Example 1: High Failure Rate (10% of operations fail)
Test application behavior under frequent I/O failures:
```bash
# Edit args.json
cat > args.json << 'EOF'
{
  "fault_injection": {
    "fail_rate": 10,
    "delay_ms": 0,
    "drop_writes": false,
    "permanent_write": true,
    "transient_write_error_rate": 0.0,
    "silent_corruption": false
  }
}
EOF

# Mount and test
./passthrough -f /mnt/test
h5dump /mnt/test/file.h5
```

### Example 2: Transient Write Errors (25% transient error rate)
Simulate occasional, non-permanent write failures:
```json
{
  "fault_injection": {
    "fail_rate": 0,
    "delay_ms": 0,
    "drop_writes": false,
    "permanent_write": false,
    "transient_write_error_rate": 0.25,
    "silent_corruption": false
  }
}
```

### Example 3: Delayed I/O with Low Failure Rate
Add latency and occasional failures:
```json
{
  "fault_injection": {
    "delay_ms": 100,
    "fail_rate": 5,
    "drop_writes": false,
    "permanent_write": true,
    "transient_write_error_rate": 0.0,
    "silent_corruption": false
  }
}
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

Run the comprehensive test suite:
```bash
make test
```

Run HDF5-specific fault tests:
```bash
chmod +x test_h5dump_faults.sh
./test_h5dump_faults.sh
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

## Project Status

Active development for PhD research.