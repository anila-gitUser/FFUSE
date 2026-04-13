# HDF5 FAULT INJECTION TEST PHASES

┌─────────────────────────────────────────────────────────────────────────────┐
│                    HDF5 FAULT INJECTION TEST PHASES                         │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 1: BASELINE TESTING (No Faults)                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   None                                                         │
│ Fault Models:   None                                                         │
│ Config:         config/args_baseline.json                                    │
│ Purpose:        Create baseline file and establish reference hash           │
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
│ Operations:     Read, Write                                                   │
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
│ Operations:     Read, Write                                                   │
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
│ Operations:     Read                                                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 5: MULTIPLE SIMULTANEOUS FAULTS (CASCADING)                            │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Mixed Error Codes                                              │
│                  • Error sequences: EIO → EAGAIN → EINTR → ENOMEM → EIO     │
│ Fault Models:   (All fault models combined)                                   │
│                  • Delay (maybe_delay)                                       │
│                  • Fail Rate (8% probability)                                │
│                  • Transient Write Error Rate (12% probability)              │
│                  • Drop Writes (mode 1)                                      │
│                  • Silent Corruption (true)                                  │
│ Config:         config/args_cascading.json                                   │
│                  • delay_ms: 5                                               │
│                  • fail_rate: 15                                             │
│                  • transient_write_error_rate: 0.08                          │
│                  • drop_writes: 1                                            │
│                  • silent_corruption: true                                   │
│ Scenarios:      • Rapid sequential operations (read, write, read, write...)  │
│                  • Mixed error codes in sequence                             │
│                  • Combined fault configuration                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ PHASE 6: DELAYED FAULT INJECTION (HIGH LATENCY + FAULTS)                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ Error Models:   Timeout/latency-related errors                                │
│                  • Latency tolerance with 5s/10s/30s timeouts               │
│ Fault Models:   High Latency + Fault Injection                                │
│                  • Delay (maybe_delay) - 50ms per operation                 │
│                  • Fail Rate (8% probability)                                │
│                  • Transient Error Rate (12% probability)                   │
│ Config:         config/args_delayed_injection.json                          │
│                  • delay_ms: 50                                              │
│                  • fail_rate: 8                                               │
│                  • transient_write_error_rate: 0.12                          │
│ Focus:          Timeout handling, retry logic, throughput degradation       │
│ Operations:     Stress test with high latency and faults                     │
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
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ FAULT INJECTION MODEL SUMMARY                                                │
├─────────────────────────────────────────────────────────────────────────────┤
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