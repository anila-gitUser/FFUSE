# FAULT INJECTION TEST PHASES

## ORCHESTRATION WORKFLOW (Updated for 7-Phase Testing)

The `orchestrate_tests.sh` script cycles through all 7 fault injection configurations and runs complete testing across all phases.

### Workflow Overview
```
Setup → For each phase (baseline, errors, short_io, transient, cascading, delayed_injection, silent_corruption):
            → Mount FUSE (phase-specific config)
            → Run complete test suite
            → Save phase-specific results
            → Stop FUSE
            ↓
         Merge all phase results
            ↓
         Analyze merged results
            ↓
         Generate report
```

---

## TEST PHASES

┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: BASELINE TESTING (No Faults)                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   None                                                         │
│ Fault Models:   None                                                         │
│ Config:         config/args_baseline.json                                    │
│ Purpose:        Create baseline file and establish reference hash           │
│ Output:         test_results_baseline.json                                  │
│ Key Metrics:    Success rate 100%, crash rate 0%                            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 2: SINGLE ERROR CODE INJECTION                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   POSIX Error Codes                                             │
│                  • EIO (5)          - I/O error (fatal)                      │
│                  • EAGAIN (11)      - Resource temporarily unavailable       │
│                  • EINTR (4)        - Interrupted system call (transient)    │
│                  • ENOMEM (12)      - Out of memory (fatal)                  │
│                  • ENOSPC (28)      - No space left on device (fatal)        │
│ Fault Models:   Permanent Write Failure (xmp_write:644-650)                  │
│                  Permanent Read Failure (xmp_read:575-580)                    │
│ Config:         config/args_errors.json                                     │
│                  • permanent_write: true                                     │
│                  • error_code: dynamically set (0, 5, 11, 4, 12, 28)         │
│ Operations:     Read, Write (5 error codes × 2 operations = 10 tests)        │
│ Output:         test_results_errors.json                                    │
│ Key Metrics:    Crash rate per error code, error detection rate             │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 3: SHORT READ/WRITE TESTING                                           │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Short I/O Return Values                                      │
│                  • Short by 512 bytes                                       │
│                  • Short by 1024 bytes                                      │
│                  • Short by 2048 bytes                                      │
│                  • Short by 3072 bytes                                      │
│ Fault Models:   Short Write (xmp_write:680-699)                             │
│                  • Reports fewer bytes written than requested              │
│                  Short Read (xmp_read:592-610)                               │
│                  • Returns fewer bytes read than requested                 │
│ Config:         config/args_short_io.json                                   │
│                  • short_read_bytes: 512                                    │
│                  • short_write_bytes: 512                                    │
│ Operations:     Read, Write (4 variants × 2 operations = 8 tests)            │
│ Output:         test_results_short_io.json                                  │
│ Key Metrics:    Retry success rate, data loss detection, completion time    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 4: TRANSIENT ERROR TESTING                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Transient POSIX Errors                                        │
│                  • EAGAIN (11) with 1/3/5 retries before success           │
│                  • EINTR (4)  with 1/3/5 retries before success           │
│ Fault Models:   Transient Write Error Rate (xmp_write:652-658)              │
│                  Transient Read Error Rate (xmp_read:582-590)                │
│ Config:         config/args_transient.json                                  │
│                  • transient_write_error_rate: 0.15 (15% probability)        │
│ Operations:     Read (2 error types × 3 retry scenarios = 6 tests)          │
│ Output:         test_results_transient.json                                 │
│ Key Metrics:    Retry count accuracy, recovery success, timeout behavior    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 5: MULTIPLE SIMULTANEOUS FAULTS (CASCADING)                            │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Mixed Error Codes                                              │
│                  • Error sequences: EIO → EAGAIN → EINTR → ENOMEM → EIO     │
│ Fault Models:   (All fault models combined)                                   │
│                  • Delay (5ms)                                               │
│                  • Fail Rate (15% probability)                               │
│                  • Transient Write Error Rate (8% probability)               │
│                  • Drop Writes (mode 1)                                      │
│                  • Silent Corruption (true)                                  │
│ Config:         config/args_cascading.json                                   │
│                  • delay_ms: 5                                               │
│                  • fail_rate: 15                                             │
│                  • transient_write_error_rate: 0.08                          │
│                  • drop_writes: 1                                            │
│                  • silent_corruption: true                                   │
│ Scenarios:      • Rapid sequential operations                               │
│                  • Mixed error codes in sequence                             │
│                  • Combined fault configuration                              │
│ Output:         test_results_cascading.json                                 │
│ Key Metrics:    FIORE score, robustness under stress                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 6: DELAYED FAULT INJECTION (HIGH LATENCY + FAULTS)                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Timeout/latency-related errors                                │
│                  • Latency tolerance with 5s/10s/30s timeouts               │
│ Fault Models:   High Latency + Fault Injection                                │
│                  • Delay (50ms per operation)                                 │
│                  • Fail Rate (8% probability)                                │
│                  • Transient Error Rate (12% probability)                   │
│ Config:         config/args_delayed_injection.json                          │
│                  • delay_ms: 50                                              │
│                  • fail_rate: 8                                               │
│                  • transient_write_error_rate: 0.12                          │
│ Test Scenarios: Short timeout (5s), Medium timeout (10s), Long timeout (30s), Stress test │
│ Operations:     Stress test with high latency and faults                     │
│ Output:         test_results_delayed_injection.json                          │
│ Key Metrics:    Timeout handling, retry logic, throughput degradation       │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 7: SILENT BIT CORRUPTION (DATA INTEGRITY)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   None (no error reporting)                                      │
│ Fault Models:   HDF5 Silent Corruption (xmp_write:667-678)                   │
│                  • 5% chance of corruption on .h5 files                      │
│                  • Corrupts 4 bytes at random offset (100-1100)             │
│                  • No error reported to application                          │
│ Config:         config/args_silent_corruption.json                          │
│                  • delay_ms: 2                                               │
│                  • silent_corruption: true                                   │
│ Focus:          Checksum validation, data integrity checks                   │
│ Operations:     Read, Write, Mixed                                           │
│ Detection:      Hash comparison against baseline                             │
│ Output:         test_results_silent_corruption.json                          │
│ Key Metrics:    Corruption detection rate, checksum validation effectiveness │
└─────────────────────────────────────────────────────────────────────────────┘

---

## FAULT INJECTION MODEL SUMMARY

┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│  Fault Type         | Location          | Config Parameter                  │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Delay              | xmp_read:569-572  | fi_delay_ms                        │
│                     | xmp_write:638-642 |                                    │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Permanent Error    | xmp_read:575-580  | fi_permanent_write + fi_error_code │
│                     | xmp_write:644-650 |                                    │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Transient Error    | xmp_read:582-590  | fi_transient_write_error_rate      │
│                     | xmp_write:652-658 |                                    │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Drop Writes        | xmp_write:660-665 | fi_drop_writes                     │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Silent Corruption  | xmp_write:667-678 | fi_silent_corruption               │
│  ─────────────────────────────────────────────────────────────────────────── │
│  Short I/O          | xmp_read:592-610  | fi_short_read_bytes                │
│                     | xmp_write:680-699 | fi_short_write_bytes               │
│  ─────────────────────────────────────────────────────────────────────────── │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

---

## EXPECTED TEST COUNTS

| Phase | Test Types | Expected Tests | Focus Area |
|-------|-----------|----------------|------------|
| baseline | Baseline checkpoint creation, Normal I/O | 2 tests | Establish reference metrics |
| errors | EIO, EAGAIN, EINTR, ENOMEM, ENOSPC × Workloads | 10 tests (5×2) | Error code handling |
| short_io | 512, 1024, 2048, 3072 bytes short × Workloads | 8 tests (4×2) | Partial I/O retry logic |
| transient | EAGAIN, EINTR × 1,3,5 retry scenarios × Workloads | 12 tests (2×3×2) | Recovery testing |
| cascading | Rapid operations, Error sequences, Combined config | 3-10 tests | Stress testing |
| delayed_injection | 5s, 10s, 30s timeouts + stress test × Workloads | 8 tests (4×2) | Timeout and latency |
| silent_corruption | Multiple corruption rates × Workloads | 8-12 tests | Data integrity checks |

**Total Expected Tests:** Approximately 43-62 tests (can scale based on corruption rate iterations)

**Supported Workloads:**
- **LAMMPS**: Molecular dynamics simulation checkpoint I/O
- **ResNet-50**: Deep learning model training checkpoint I/O

---

## OUTPUT FILES

After running `./test_results/orchestrate_tests.sh all`, you'll have:

### Phase-Specific Results
```
test_results_baseline.json              # Phase 1: No fault injection
test_results_errors.json                # Phase 2: Error code injection (10% fail rate)
test_results_short_io.json              # Phase 3: Short read/write testing (partial I/O)
test_results_transient.json             # Phase 4: Transient error testing (15% transient)
test_results_cascading.json             # Phase 5: Multiple simultaneous faults
test_results_delayed_injection.json     # Phase 6: High-latency + fault injection (50ms delay)
test_results_silent_corruption.json     # Phase 7: Silent bit corruption (no error reporting)
```

### Merged & Analyzed Results
```
test_results_merged.json        # All phases combined with metadata
test_results.json               # Copy of merged for analysis tool compatibility
test_summary.json               # Summary statistics
research_findings.json          # Analysis with FIORE score, metrics, recommendations
report.html                     # HTML dashboard report
```

### Logs
```
logs/test_execution_baseline.log            # Execution log for Phase 1
logs/test_execution_errors.log              # Execution log for Phase 2
logs/test_execution_short_io.log            # Execution log for Phase 3
logs/test_execution_transient.log           # Execution log for Phase 4
logs/test_execution_cascading.log           # Execution log for Phase 5
logs/test_execution_delayed_injection.log   # Execution log for Phase 6
logs/test_execution_silent_corruption.log   # Execution log for Phase 7
logs/analysis.log                           # Analysis execution log
```

---

## ROBUSTNESS METRICS

| Metric | Definition | Target |
|--------|-----------|--------|
| FIORE Score | Failure-to-Information Ratio: (Crashes + Silent Failures) / Total Tests | < 0.2 (Excellent), 0.2-0.5 (Good), > 0.5 (Poor) |
| Crash Rate | Percentage of tests causing application crash | < 5% (acceptable), < 2% (good) |
| Silent Failure Rate | Percentage of errors not reported to user | 0% (critical for safety) |
| Error Detection Rate | Percentage of errors properly detected and reported | > 90% (good), 100% (excellent) |
| Data Integrity Rate | Percentage of tests preserving data correctly | > 95% (acceptable), 100% (excellent) |

---

## RUNNING THE WORKFLOW

### Complete Automated Testing
```bash
cd /path/to/fault_injection_fuse
./test_results/orchestrate_tests.sh all
```

### Manual Phase-Specific Testing
```bash
./test_results/orchestrate_tests.sh start-fuse baseline
python3 test_results/test_harness.py all
./test_results/orchestrate_tests.sh stop-fuse
```