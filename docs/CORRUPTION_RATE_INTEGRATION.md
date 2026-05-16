# Corruption Rate Integration - Summary

## Changes Made

### 1. Config Files Updated
All 7 config files in `/config/` now include `corruption_rate` field:

| File | corruption_rate | silent_corruption | Use Case |
|------|-----------------|-------------------|----------|
| args_baseline.json | 0.0 | false | No faults (baseline reference) |
| args_errors.json | 0.0 | false | POSIX error code injection |
| args_short_io.json | 0.0 | false | Short read/write injection |
| args_transient.json | 0.0 | false | Transient error rates |
| args_delayed_injection.json | 0.0 | false | Delayed fault injection |
| args_cascading.json | 0.01 | true | Multiple simultaneous faults + silent corruption |
| args_silent_corruption.json | 0.001 | true | Silent bit corruption testing |

### 2. C Code Changes (passthrough.c)

**Added global variable** (line ~64):
```c
float fi_corruption_rate = 0.0;   // bit corruption rate (0.0 - 1.0)
```

**Added parsing in `parse_fault_injection_config()` function** (after line 156):
```c
/* Extract corruption_rate */
char *corruption_rate_key = strstr(fi_start, "\"corruption_rate\"");
if (corruption_rate_key) {
    sscanf(corruption_rate_key, "\"corruption_rate\": %f", &fi_corruption_rate);
    fprintf(stderr, "[CONFIG] Corruption rate set to: %f (%.2f%%)\n", fi_corruption_rate, fi_corruption_rate * 100.0);
}
```

**Added to debug output** (lines ~275-289):
```c
fprintf(stderr,
    "Fault Injection settings:\n"
    // ... other fields ...
    "  FI_CORRUPTION_RATE=%.4f\n"
    // ... other fields ...
    fi_corruption_rate,
    // ... other values ...
```

### 3. Python Test Harness Changes (test_harness.py)

**Updated `reset_fault_injection()` method** (line ~375):
- Added: `config["fault_injection"]["corruption_rate"] = 0.0`

**Updated `update_error_code_config()` method** (lines ~382-398):
- Added: `config["fault_injection"]["corruption_rate"] = 0.0`
- Added: `config["fault_injection"]["silent_corruption"] = False`
- Ensures clean state when testing error codes

**Updated `update_short_io_config()` method** (lines ~400-420):
- Added: `config["fault_injection"]["corruption_rate"] = 0.0`
- Ensures clean state when testing short I/O

**Enhanced `update_silent_corruption_config()` method** (lines ~442-467):
- Signature now accepts `corruption_rate` parameter: `corruption_rate: float = 0.001`
- Sets both `silent_corruption` and `corruption_rate` in config
- Disables all other fault modes when enabling silent corruption
- Logs corruption rate when updating config

**Phase 7 (run_phase7_silent_corruption)** (line ~2050):
- Updated call: `self.update_silent_corruption_config(config_file, True, corruption_rate)`
- Now correctly passes corruption rate for each test iteration

## Data Flow

```
Test Harness (Python)
    ↓
[Config File (JSON)]
    ↓ json.dump()
    ↓
FUSE Process (C code)
    ↓ SIGHUP signal (reload)
    ↓ parse_fault_injection_config()
    ↓ sscanf() extracts corruption_rate
    ↓
fi_corruption_rate global variable
    ↓ (Used in read/write operations for silent corruption)
```

## Verification

### Config Files
- ✓ All 7 files contain `corruption_rate` in `fault_injection` section
- ✓ All 10 required fault injection fields present in each file
- ✓ Cascading and silent corruption phases have non-zero rates (0.01 and 0.001)
- ✓ Other phases have rate = 0.0 (disabled)

### C Code
- ✓ Global variable `fi_corruption_rate` declared as float with 0.0 initialization
- ✓ Parser extracts `corruption_rate` with sscanf("%f")
- ✓ Debug output includes FI_CORRUPTION_RATE with 4 decimal places
- ✓ Consistent with other fault injection parameters

### Python Code
- ✓ All config update methods handle `corruption_rate`
- ✓ Reset functions properly zero out `corruption_rate`
- ✓ Silent corruption update accepts and uses `corruption_rate` parameter
- ✓ Phase 7 (silent_corruption) passes correct rates per iteration
- ✓ Config reload mechanism works via SIGHUP

## Testing

Run verification scripts:
```bash
# Simple config loading test
python3 test_config_loading.py

# Comprehensive integration test
python3 verify_corruption_rate_integration.py
```

## Usage in Test Phases

### Phase 2 (Single Errors)
- Sets `corruption_rate = 0.0`
- Uses error codes (EIO, EAGAIN, EINTR, etc.)

### Phase 3 (Short I/O)
- Sets `corruption_rate = 0.0`
- Uses short_read_bytes and short_write_bytes

### Phase 4 (Transient)
- Sets `corruption_rate = 0.0`
- Uses transient_write_error_rate

### Phase 5 (Cascading)
- Sets `corruption_rate = 0.01` (1% bit corruption)
- Enables `silent_corruption = true`
- Combines multiple fault types

### Phase 6 (Delayed)
- Sets `corruption_rate = 0.0`
- Uses delay_ms parameter

### Phase 7 (Silent Corruption)
- Sets `corruption_rate = 0.001, 0.01, 0.05, 0.1` (iteration-dependent)
- Enables `silent_corruption = true`
- Tests data integrity via hash comparison

## Configuration Consistency

All config update methods ensure:
1. When one fault type is enabled, others are disabled
2. `corruption_rate` is properly set or zeroed
3. FUSE config is reloaded via SIGHUP signal
4. Timeout of 0.2s between config change and test start ensures reload

## Notes

- `corruption_rate` is independent of other fault injection mechanisms
- Can be enabled alongside other faults (e.g., cascading phase)
- Value of 0.0 disables silent corruption regardless of `silent_corruption` flag
- Range: 0.0 to 1.0 (0% to 100% per-byte corruption probability)
- C code uses sscanf for flexible parsing (handles different JSON formats)
- Python code uses json.load/json.dump for strict JSON handling
