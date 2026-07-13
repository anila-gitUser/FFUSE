# FUSE Fault Injection Configuration Files

This directory contains fault injection configurations for different test phases used with LAMMPS and ResNet-50 workloads.

## Configuration Files

### args_baseline.json
**Phase:** Baseline (no faults)  
**Purpose:** Establish baseline metrics for normal I/O operations  
**Settings:**
- `fail_rate`: 0% (no errors)
- `transient_write_error_rate`: 0.0 (no transient errors)
- `drop_writes`: false (writes succeed)
- `silent_corruption`: false (data integrity preserved)

**When to use:** First phase to verify application works under normal conditions

---

### args_errors.json
**Phase:** Phase 2 - Single Error Code Injection  
**Purpose:** Test application's response to individual POSIX error codes  
**Settings:**
- `fail_rate`: 10% (1 in 10 operations fails)
- `transient_write_error_rate`: 0.0 (no transient errors)
- `permanent_write`: true (errors are permanent, not recoverable)
- `silent_corruption`: false (errors are reported)

**When to use:** Test handling of EIO, EAGAIN, ENOMEM, ENOSPC, etc.

---

### args_transient.json
**Phase:** Phase 4 - Transient Error Testing  
**Purpose:** Test retry logic and recovery from temporary errors  
**Settings:**
- `fail_rate`: 0% (no permanent errors)
- `transient_write_error_rate`: 0.15 (15% of writes experience transient failures)
- `permanent_write`: false (errors are temporary, will eventually succeed)
- `silent_corruption`: false (errors are reported)

**When to use:** Verify application correctly retries after EINTR/EAGAIN

---

### args_cascading.json
**Phase:** Phase 5+ - Cascading/Repeated Faults  
**Purpose:** Test robustness under multiple simultaneous fault modes  
**Settings:**
- `fail_rate`: 15% (permanent failures)
- `transient_write_error_rate`: 0.08 (transient failures)
- `delay_ms`: 5ms (artificial I/O delay)
- `drop_writes`: 1 (some writes are silently dropped)
- `silent_corruption`: true (some data silently corrupted)

**When to use:** Stress test application behavior under heavy fault conditions

---

### args_delayed_injection.json
**Phase:** Phase 6 - Delayed Fault Injection  
**Purpose:** Test application behavior with cumulative I/O delays and delayed fault introduction  
**Settings:**
- `fail_rate`: 8% (occasional permanent failures)
- `transient_write_error_rate`: 0.12 (12% transient write errors)
- `delay_ms`: 50ms (moderate artificial I/O delay - simulates slow storage)
- `permanent_write`: false (errors are recoverable)
- `drop_writes`: 0 (writes are not dropped)
- `silent_corruption`: false (errors are reported)

**When to use:** Test application behavior under high-latency I/O conditions with intermittent faults. Identifies timeout-related issues and tests retry logic under degraded performance.

**Key metrics:**
- Response time under delay
- Cumulative retry failures
- Timeout handling
- Performance degradation tolerance

---

### args_silent_corruption.json
**Phase:** Phase 7 - Silent Bit Corruption  
**Purpose:** Test data integrity detection and recovery from silent corruption  
**Settings:**
- `fail_rate`: 0% (no error codes reported)
- `transient_write_error_rate`: 0.0 (no transient errors)
- `delay_ms`: 2ms (minimal delay)
- `permanent_write`: false (N/A - no errors reported)
- `drop_writes`: 0 (writes complete normally)
- `silent_corruption`: true (bit-level corruption occurs silently)

**When to use:** Test data integrity checks, checksums, and silent failure detection. Critical for HDF5 which may silently read corrupted metadata or datasets without error reporting.

**Key metrics:**
- Silent data corruption detection rate
- Checksum/CRC effectiveness
- Application behavior when data is unexpectedly corrupted
- Recovery from corrupted states

---

## Configuration Parameters Reference

| Parameter | Type | Range | Description |
|-----------|------|-------|-------------|
| `delay_ms` | int | 0-1000 | Artificial delay (ms) added to I/O operations |
| `fail_rate` | int | 0-100 | Percentage of operations that return permanent errors |
| `transient_write_error_rate` | float | 0.0-1.0 | Rate of transient write errors (fail then succeed) |
| `permanent_write` | bool | true/false | If true, write errors are permanent; if false, recoverable |
| `drop_writes` | int | 0-1 | If non-zero, some writes are silently dropped |
| `silent_corruption` | bool | true/false | If true, data may be silently corrupted without error |

---

## How Orchestration Uses These

The **orchestrate_tests.sh** script loads the appropriate config for each test phase:

```bash
# Copy phase-specific config to args.json before starting FUSE
cp config/args_baseline.json args.json              # Phase 1: Baseline
cp config/args_errors.json args.json                # Phase 2: Error injection
cp config/args_transient.json args.json             # Phase 4: Transient errors
cp config/args_cascading.json args.json             # Phase 5: Cascading faults
cp config/args_delayed_injection.json args.json     # Phase 6: Delayed injection
cp config/args_silent_corruption.json args.json     # Phase 7: Silent corruption
```

The FUSE passthrough.c reads `args.json` at startup and applies these fault injection settings.

---

## Creating Custom Configurations

To create a custom configuration:

1. Copy one of the existing configs as a template
2. Modify the `fault_injection` parameters
3. Save as `args_custom.json`
4. Update **orchestrate_tests.sh** to load it at the appropriate phase

Example:
```json
{
  "description": "Custom: Heavy transient error testing",
  "fuse_args": [...],
  "fault_injection": {
    "delay_ms": 2,
    "fail_rate": 0,
    "transient_write_error_rate": 0.5,
    "permanent_write": false,
    "drop_writes": false,
    "silent_corruption": false
  }
}
```
