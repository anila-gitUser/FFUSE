# Test Harness Bug Fixes - Summary

## Issues Fixed

### Issue 1: Cascading Phase Tests Bypass FUSE Fault Injection

**Problem:**
- `burst_errors` test: Only called `run_h5dump()` without updating FUSE config
- `mixed_faults` test: Had error sequence but never injected actual error codes
- 15% fail rate resulted in random successes

**Fix:**
- Added `update_cascading_config()` method to dynamically update FUSE config
- Changed `burst_errors` to use high failure rate (100%) with actual config updates
- Changed `mixed_faults` to iterate through actual error codes (5, 11, 4, 12, 5) and inject each one
- Increased fail_rate from 15% to 100% to ensure faults occur

**Code Changes:**
```python
# Added new method
def update_cascading_config(self, config_file: Path, **kwargs) -> None:
    """Update cascading fault config with multiple parameters"""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        for key, value in kwargs.items():
            if key in config["fault_injection"]:
                config["fault_injection"][key] = value
        
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        self.reload_fuse_config()
    except Exception as e:
        print(f"[ERROR] Failed to update cascading config: {e}")
```

**Impact:**
- Cascading tests now properly inject faults
- Tests will show actual crash/behavior under fault conditions
- Silent failures can be properly detected

---

### Issue 2: Silent Corruption Phase Not Actually Injecting Corruption

**Problem:**
- Set `silent_corruption: true` in test_config but never enabled it in FUSE
- Ran `run_h5dump()` multiple times on same file
- Baseline hash == Result hash = no corruption occurred
- Reported "corruption_detected=False" incorrectly

**Fix:**
- Added `update_silent_corruption_config()` method to enable/disable silent corruption
- Call config update before running tests: `self.update_silent_corruption_config(config_file, enable=True)`
- Print hash after each iteration to show corruption detection
- Disable silent corruption after tests complete

**Code Changes:**
```python
# Added new method
def update_silent_corruption_config(self, config_file: Path, enable: bool) -> None:
    """Enable or disable silent corruption in config"""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        config["fault_injection"]["silent_corruption"] = enable
        
        # When enabling silent corruption, disable other fault modes
        if enable:
            config["fault_injection"]["fail_rate"] = 0
            config["fault_injection"]["error_code"] = 0
            config["fault_injection"]["transient_write_error_rate"] = 0.0
            config["fault_injection"]["drop_writes"] = False
            config["fault_injection"]["short_read_bytes"] = 0
            config["fault_injection"]["short_write_bytes"] = 0
        
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        self.reload_fuse_config()
    except Exception as e:
        print(f"[ERROR] Failed to update silent corruption config: {e}")
```

**Impact:**
- Silent corruption will actually be injected by FUSE
- Hash changes will be properly detected
- Tests will reveal whether HDF5 detects silent corruption

---

### Issue 3: Delayed Injection Uses Low Failure Rates

**Problem:**
- `fail_rate: 8` = 92% success probability
- Short test operations with few I/O ops
- Randomly missed all faults due to probability
- Reported 0% crash rate incorrectly

**Fix:**
- Changed fail_rate from 8% to 100% in all scenarios
- Added explicit error_code injection to some scenarios
- Increased delay from 50ms to 100ms for stress test
- Ensure faults actually occur during tests

**Code Changes:**
```python
# Changed scenario configs from:
"config": {"delay_ms": 50, "fail_rate": 8, "transient_error_rate": 0.12}

# To:
"config": {"delay_ms": 50, "fail_rate": 100, "error_code": 5}
```

**Impact:**
- Faults will consistently occur in delayed injection tests
- Will properly test timeout handling under guaranteed fault conditions
- Will show real crash rates instead of random misses

---

### Issue 4: False Data Integrity Claims

**Problem:**
- Silent corruption tests reported `result_hash == baseline_hash`
- This meant file wasn't actually corrupted
- But test claimed "data_integrity_ok" without corruption
- Hash computation happened on same file each time

**Fix:**
- Enable silent corruption in FUSE config before reading
- Compute hash after each read operation
- Print hashes for visibility during test run
- Properly detect hash mismatches when corruption occurs

**Code Changes:**
```python
# Before each read
self.update_silent_corruption_config(config_file, enable=True)
time.sleep(0.2)

# After each read
result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
if result["success"]:
    result_hash = self.compute_file_hash(str(self.mount_dir / "test_baseline.h5"))
    print(f"  [HASH] Iteration {i+1}: {result_hash}")
    if result_hash != self.baseline_hash:
        print(f"  [CORRUPTION] Iteration {i+1}: Hash mismatch detected!")
```

**Impact:**
- Hash will change when silent corruption is injected
- Tests will accurately report whether corruption occurred
- No more false data integrity claims

---

## Test Phase Improvements Summary

| Phase | Before | After |
|-------|--------|-------|
| **Cascading** | Random success, no actual faults | 100% fault injection, actual error codes |
| **Delayed** | 8% fail_rate, random misses | 100% fail_rate, guaranteed faults |
| **Silent Corruption** | No corruption, false integrity | Actual corruption, real detection |

---

## Expected Results After Fixes

### Cascading Phase (3 tests)
- **Test 1** (`delay_errors_rate`): Should crash or show errors with 100% fail_rate
- **Test 2** (`burst_errors`): Should show multiple failures with 100% fail_rate
- **Test 3** (`mixed_faults`): Should crash on each injected error code

### Delayed Injection Phase (4 tests)
- All tests should show crashes or errors with 100% fail_rate
- Will properly test timeout handling under fault conditions
- Higher crash rates expected

### Silent Corruption Phase (3 tests)
- Hashes will change after corrupted reads
- `corruption_detected` should be `True` for all tests
- Will reveal if HDF5 detects silent corruption

---

## How to Run Fixed Tests

```bash
# Run cascading phase only
./test_results/orchestrate_tests.sh cascading

# Run delayed injection only
./test_results/orchestrate_tests.sh delayed_injection

# Run silent corruption only
./test_results/orchestrate_tests.sh silent_corruption

# Run all phases
./test_results/orchestrate_tests.sh all

# View results
cat /home/anila/test_results/report.html
```

---

## Files Modified

1. `/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/test_results/test_harness.py`
   - Added `update_cascading_config()` method
   - Added `update_silent_corruption_config()` method
   - Fixed `run_phase5_cascading()` to properly inject faults
   - Fixed `run_phase6_delayed_injection()` with 100% fail_rate
   - Fixed `run_phase7_silent_corruption()` to enable corruption

---

## Verification Steps

After running tests, verify:

1. **Cascading Phase Results:**
   ```bash
   cat /home/anila/test_results/test_results_cascading.json | grep application_crashed
   # Should show some crashes (not all false)
   ```

2. **Delayed Injection Results:**
   ```bash
   cat /home/anila/test_results/test_results_delayed_injection.json | grep exit_code
   # Should show non-zero exit codes (not all 0)
   ```

3. **Silent Corruption Results:**
   ```bash
   cat /home/anila/test_results/test_results_silent_corruption.json | grep hash_mismatch
   # Should show some hash_mismatch: true (not all false)
   ```

---

## Configuration Files Used

Test harness now correctly updates these config files during test execution:

1. `config/args_cascading.json` - Cascading fault injection
2. `config/args_delayed_injection.json` - High latency + faults
3. `config/args_silent_corruption.json` - Silent bit corruption

All config updates trigger FUSE config reload via SIGHUP signal.