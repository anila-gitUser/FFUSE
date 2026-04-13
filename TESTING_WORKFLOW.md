# HDF5 Fault Injection Testing Workflow

## Research Objectives

This workflow addresses these key research questions:
1. **Fault Handling**: Can the application handle faults well?
2. **Data Integrity**: Does it produce wrong results or ignore faults?
3. **Robustness**: How robust is the application?
4. **Working Conditions**: When does it work and when does it fail?
5. **Short Read/Write Handling**: Are failure types like short reads/writes handled correctly?
6. **Error Code Handling**: What happens when errors are returned from read/write?

## 1. Testing Environment Setup

### Prerequisites
```bash
# Install dependencies
sudo apt-get install libhdf5-dev hdf5-tools python3-h5py

# Create test directories
mkdir -p /home/anila/fuse_test/backing
mkdir -p /home/anila/fuse_test/mount
mkdir -p /home/anila/test_results/{logs,reports,data}
```

### FUSE Mount Configuration
```bash
# Build passthrough FUSE module
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse
make clean
make

# Mount FUSE with fault injection enabled
./debug_fuse.sh start
```

## 2. Error Model Categories

### A. POSIX I/O Error Codes (from `man 2 read`/write)
To test realistic error scenarios, use these error codes:

| Error Code | Error Name | Scenario | Impact |
|-----------|-----------|----------|--------|
| EAGAIN (11) | Resource temporarily unavailable | Transient I/O stall | Should retry |
| EBADF (9) | Bad file descriptor | File handle corrupted | Fatal |
| EFAULT (14) | Bad address | Memory corruption | Fatal |
| EINTR (4) | Interrupted system call | Signal received | Should retry |
| EINVAL (22) | Invalid argument | Bad offset/size | Fatal |
| EIO (5) | Input/output error | Hardware failure | Fatal |
| EISDIR (21) | Is a directory | Wrong operation type | Fatal |
| ENOMEM (12) | Out of memory | Allocation failed | Fatal |
| ENOSPC (28) | No space left on device | Disk full (writes) | Fatal for writes |
| EPERM (1) | Operation not permitted | Insufficient permission | Fatal |

### B. I/O Operation Faults

**Short Reads:**
- Request 4096 bytes but return only N bytes (N < 4096)
- Tests: Does application handle partial reads?

**Short Writes:**
- Request to write 4096 bytes but report only N bytes written
- Tests: Does application retry? Does it lose data?

**Transient Errors:**
- First 3 attempts fail with EINTR/EAGAIN
- 4th attempt succeeds
- Tests: Retry logic correctness

**Silent Data Corruption:**
- Data read/written but with bit flips
- Tests: Does the application verify data integrity?

### C. Fault Modes

1. **Single Fault**: Inject once at specific offset
2. **Repeated Fault**: Inject N times at regular intervals
3. **Random Fault**: Inject at random locations/times
4. **Cascading Fault**: Multiple correlated faults
5. **Recovery Fault**: Fault during recovery operation

## 3. Current Test Framework Architecture

### Consolidated Test Harness (Current Implementation)

The framework uses a centralized test harness approach for maintainability:

```
test_results/
├── orchestrate_tests.sh          # Master orchestrator (entry point)
├── test_harness.py               # Unified test executor (all phases)
├── generate_fault_configs.py     # Configuration generator
├── analyze_results.py            # Results analysis engine
├── sample_tests.py               # Interactive reference
├── configs/                      # Auto-generated test configurations
├── logs/                         # Test execution logs
├── reports/                      # Results and analysis outputs
└── data/                         # Test data files
```


### Test Harness Phases

Run via: `python3 test_results/test_harness.py [phase]` or `orchestrate_tests.sh [command]`

| Phase | Tests | Command | Purpose |
|-------|-------|---------|----------|
| **baseline** | Normal I/O (read/write) | `test_harness.py baseline` | Establish baseline metrics |
| **errors** | All 12 POSIX error codes × 2 ops | `test_harness.py errors` | Test single error handling |
| **short-io** | Short reads/writes (4 variants) | `test_harness.py short-io` | Test partial I/O handling |
| **transient** | Retry scenarios (3 error types) | `test_harness.py transient` | Test retry logic |
| **all** | All phases sequentially | `test_harness.py all` | Complete test suite (~40 min) |

### Execution Quick Reference

```bash
# Complete workflow (setup, run, analyze)
./test_results/orchestrate_tests.sh all

# Individual phases
python3 test_results/test_harness.py baseline
python3 test_results/test_harness.py errors
python3 test_results/test_harness.py short-io
python3 test_results/test_harness.py transient

# View results
cat /home/anila/test_results/reports/research_findings.json
```

## 4. Testing Procedure

### Overview: Complete Workflow

**Start-to-finish testing (recommended for first run):**
```bash
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse
./test_results/orchestrate_tests.sh all
```

This runs:
1. Environment setup and validation
2. FUSE mount initialization
3. Generate test configurations
4. Execute all test phases
5. Analyze results and generate insights
6. Create research findings report
7. Cleanup

**Timeline:** ~40 minutes for complete suite

---

### Phase 1: Baseline Testing (No Faults)

**What:** Normal I/O operations without fault injection  
**Why:** Establish metrics for comparison

```bash
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse
python3 test_results/test_harness.py baseline
```

**Outputs:**
- `/home/anila/test_results/reports/test_results.json` - Raw metrics
- Baseline read/write performance and integrity established

---

### Phase 2: Single Error Code Testing

**What:** Inject each POSIX error code once during read/write  
**Why:** Test error handling for individual fault scenarios  
**Coverage:** 12 error codes × 2 operations (read, write) = 24 tests

```bash
python3 test_results/test_harness.py errors
```

**Errors tested:**
- EAGAIN, EBADF, EFAULT, EINTR, EINVAL, EIO, EISDIR, ENOMEM, ENOSPC, EPERM, EACCES, EBUSY

**Outputs:**
- Crash rate per error code
- Silent failure detection
- Error recovery success

---

### Phase 3: Short Read/Write Testing

**What:** Return fewer bytes than requested  
**Why:** Test partial I/O handling and retry logic  
**Coverage:** 4 scenarios × 2 operations = 8 tests

```bash
python3 test_results/test_harness.py short-io
```

**Scenarios:**
- Return 50% of requested bytes
- Return 75% of requested bytes
- Return 1 byte
- Return 0 bytes

**Outputs:**
- Retry success rate
- Data loss detection
- Handling of edge cases

---

### Phase 4: Transient Error Testing

**What:** Inject error that fails N times then succeeds  
**Why:** Test retry loop correctness  
**Coverage:** 3 error types × 3 retry counts = 9 tests

```bash
python3 test_results/test_harness.py transient
```

**Configurations:**
- EAGAIN: Fail 1x, 3x, 5x then succeed
- EINTR: Fail 1x, 3x, 5x then succeed
- ENOSPC: Fail 1x, 3x, 5x then succeed

**Outputs:**
- Retry count accuracy
- Recovery success after transient faults
- Timeout behavior

---

### Phase 5: Analysis and Reporting

**Automatic (run after all phases):**
```bash
python3 test_results/analyze_results.py
```

**Generates:**
- `research_findings.json` - Quantified robustness metrics
- `test_summary.json` - Overall test statistics  
- `report.html` - Visual dashboard

**Metrics computed:**
- FIORE Score (Fault Injection Robustness Evaluation): 0.0-1.0
- Crash rate (%)
- Silent failure rate (%)
- Error detection rate (%)
- Data integrity rate (%)
- Short I/O recovery rate (%)

## 5. Analysis Framework

### Metrics to Collect

**Robustness Metrics:**
- Did application crash? (Y/N)
- Did application silently fail? (Y/N)
- Did application retry? (Y/N)
- Number of retries

**Data Integrity Metrics:**
- Did data match baseline? (Y/N)
- Bit error rate (BER)
- Checksum verification result

**Performance Metrics:**
- Time to failure (if applicable)
- Number of failed I/O operations
- Percentage of successful retries

**Error Handling Metrics:**
- Error codes returned to user
- Recovery success rate
- Cascading failure count

### Data Collection Template
```json
{
  "test_id": "error_EIO_single_read",
  "timestamp": "2026-03-03T10:30:45Z",
  "test_config": {
    "error_code": "EIO",
    "operation": "read",
    "injection_count": 1,
    "injection_offset": 8192
  },
  "results": {
    "application_crashed": false,
    "silent_failure": false,
    "error_reported": true,
    "retried": false,
    "data_integrity": "corrupted",
    "execution_time_ms": 245
  },
  "observations": "Application detected error and terminated cleanly"
}
```

## 6. Results Analysis and Insights

### Analysis Steps

1. **Collection** - Run all test cases and collect metrics
2. **Organization** - Group results by:
   - Error type (EIO, EAGAIN, etc.)
   - Operation type (read, write, mixed)
   - Fault model (single, transient, cascading)
3. **Comparison** - Compare against baseline (no faults)
4. **Correlation** - Find patterns:
   - Which errors cause crashes?
   - Which are silently ignored?
   - Which trigger retries?
5. **Visualization** - Create charts:
   - Error handling success rate by error type
   - Data corruption rate vs error type
   - Crash rate vs fault frequency
6. **Conclusions** - Answer research questions:
   - Robustness assessment
   - Fault hiding (silent failures)
   - Error handling quality

### Research Insights

**Question 1: Application cannot handle faults well**
- Metrics: Crash rate, error detection rate, recovery success
- Success criteria: <5% crash rate, >95% error detection

**Question 2: Do they produce wrong results / ignore faults?**
- Metrics: Data corruption rate, silent failure rate
- Compare baseline data vs faulty data

**Question 3: Are they robust?**
- Metrics: FIORE score = (crashes + silent failures) / total_tests
- Lower FIORE = more robust

**Question 4: When is it working?**
- Metrics: Success rate by condition
- Identify patterns (e.g., works for EIO, fails for ENOMEM)

**Question 5: How are short reads/writes handled?**
- Metrics: Retry rate, data loss rate
- Check for proper error handling of partial I/O

## 7. Reporting

### Test Report Template
```
## Test Summary
- Total Tests: X
- Passed: Y
- Failed: Z
- Crashed: W

## Key Findings
1. Application handles [error type] well/poorly
2. Silent failures occur in [scenario]
3. Robustness score: [FIORE value]

## Detailed Results
[Breakdown by error type, with charts and statistics]

## Recommendations
- Improve error handling for [error type]
- Add retry logic for [operation]
- Implement data integrity checks
```

## 8. Future Roadmap: Modularized Test Cases (Next Milestone)

### Vision

As the test suite grows, the consolidated approach will evolve into a **modularized structure** where individual test classes and modules are organized by test category. This provides:

- Better code organization and discoverability
- Easier selective test execution (e.g., run only error_code_tests)
- Improved maintainability as more test cases are added
- Clear separation of concerns for each test category

### Planned Structure

```
test_cases/
├── __init__.py
├── conftest.py                # Pytest fixtures and configuration
│
├── basic_io_tests/            # Normal I/O without faults
│   ├── __init__.py
│   ├── test_read_basic.py     # Single read operation
│   ├── test_write_basic.py    # Single write operation
│   └── test_read_write_mixed.py  # Mixed I/O patterns
│
├── error_code_tests/          # Individual error code handling
│   ├── __init__.py
│   ├── test_error_eagain.py   # Transient unavailable
│   ├── test_error_eio.py      # Hardware failure
│   ├── test_error_enomem.py   # Out of memory
│   ├── test_error_enospc.py   # No space left
│   └── test_error_*.py        # (remaining 8 error codes)
│
├── short_io_tests/            # Partial I/O handling
│   ├── __init__.py
│   ├── test_short_read.py     # Read returns <N bytes
│   ├── test_short_write.py    # Write returns <N bytes
│   └── test_cascading_short.py  # Multiple short operations
│
├── fault_recovery_tests/       # Fault recovery verification
│   ├── __init__.py
│   ├── test_retry_logic.py    # Verify retry behavior
│   ├── test_error_handling.py # Error handling quality
│   └── test_consistency.py    # Data consistency checks
│
└── stress_tests/              # High-frequency faults
    ├── __init__.py
    ├── test_random_faults.py     # Random fault injection
    ├── test_high_frequency.py    # Frequent faults
    └── test_cascading_faults.py  # Multiple simultaneous
```

### Migration Path

**Phase 1 (Current):** Consolidated test_harness.py
- All 120+ tests in single orchestrated flow
- Use: `python3 test_results/test_harness.py [phase]`

**Phase 2 (Next Milestone):** Modularized test_cases/
- Test logic extracted into individual pytest modules
- Use: `pytest test_cases/` or `pytest test_cases/error_code_tests/`
- Maintain: orchestrate_tests.sh to run all phases

**Phase 3 (Future):** Automated test selection
- Run specific error codes, operations, or fault models
- Use: `pytest test_cases/ -m error_code:EIO` 
- Configuration-driven test discovery

### Benefits of Modularization

1. **Discoverability** - Easy to find and understand specific tests
2. **Parallel Execution** - Run tests in parallel with pytest-xdist
3. **Selective Testing** - Run only relevant tests for quick validation
4. **Code Reuse** - Share fixtures and utilities across test files
5. **Documentation** - Each test file documents its scenario clearly
6. **Integration** - Drop into CI/CD pipelines naturally

## 10. Key Questions to Answer in Paper

1. **Fault Handling Capability**
   - What percentage of faults are detected?
   - Does the application crash on certain error codes?

2. **Silent Failures**
   - How often does corruption go unnoticed?
   - Which operations are most vulnerable?

3. **Robustness Ranking**
   - Rank application robustness by error type
   - Identify most critical weaknesses

4. **Short I/O Recovery**
   - Does application retry after short reads/writes?
   - Is retry logic correct?

5. **Error Information**
   - What error codes does application report?
   - Does it match injected errors?

6. **Recommendations**
   - Which operations need error handling?
   - What error codes need special handling?
