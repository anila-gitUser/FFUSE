# Silent Corruption Fix - Visual Guide

## Problem Flow (BEFORE FIX)

```
┌─────────────────────────────────────────────────────────────────┐
│ ORCHESTRATE_TESTS.SH: ./orchestrate_tests.sh silent_corruption  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
        ┌───────────────────────────────────────┐
        │ TEST HARNESS BASELINE (if not run)    │
        ├───────────────────────────────────────┤
        │ Compute baseline hashes               │
        │ baseline_lammps_checkpoint_hash = ... │
        │ Store in INSTANCE VARIABLE            │
        └───────────────────────────────────────┘
                     │
                     │ Process Exits
                     ▼ [HASHES LOST! ❌]
        ┌───────────────────────────────────────┐
        │ TEST HARNESS SILENT_CORRUPTION        │
        │ (NEW INSTANCE - FRESH START)          │
        ├───────────────────────────────────────┤
        │ baseline_lammps_checkpoint_hash = None│ ← NEW instance!
        │                                       │
        │ For each test:                        │
        │   result_hash = compute_hash()        │
        │   if baseline_hash == None: ❌        │
        │     WARNING: Cannot detect corruption │
        │                                       │
        └───────────────────────────────────────┘
```

## Solution Flow (AFTER FIX)

```
┌─────────────────────────────────────────────────────────────────┐
│ ORCHESTRATE_TESTS.SH: ./orchestrate_tests.sh silent_corruption  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
        ┌───────────────────────────────────────┐
        │ TEST HARNESS BASELINE                 │
        ├───────────────────────────────────────┤
        │ Compute baseline hashes:              │
        │ • baseline_hash = compute(test.h5)    │
        │ • baseline_lammps_checkpoint_hash = ..│
        │ • baseline_resnet_checkpoint_hash = ..│
        │                                       │
        │ [NEW] save_baseline_hashes()          │
        │   ↓                                   │
        │   Save to baseline_hashes.json ✅     │
        │   {                                  │
        │     "baseline_hash": "ccecbe49...",   │
        │     "baseline_lammps_checkpoint_hash":│
        │       "4522b68c...",                  │
        │     "baseline_resnet_checkpoint_hash":│
        │       "a1b2c3d4..."                   │
        │   }                                   │
        └───────────────────────────────────────┘
                     │
                     │ Process Exits
                     ▼ [JSON FILE SAVED! ✅]
        ┌───────────────────────────────────────┐
        │ TEST HARNESS SILENT_CORRUPTION        │
        │ (NEW INSTANCE)                        │
        ├───────────────────────────────────────┤
        │ [NEW] load_baseline_hashes()          │
        │   ↓                                   │
        │   Read baseline_hashes.json           │
        │   Restore instance variables ✅       │
        │   baseline_lammps_checkpoint_hash = ..│
        │                                       │
        │ For each test:                        │
        │   result_hash = compute_hash()        │
        │   if baseline_hash == result_hash:    │
        │     hash_mismatch = False ✅          │
        │   else:                               │
        │     hash_mismatch = True              │
        │     CORRUPTION DETECTED! ✅           │
        │                                       │
        └───────────────────────────────────────┘
```

## Data Flow Diagram

```
                PHASE 1: BASELINE
    ┌─────────────────────────────────────┐
    │                                     │
    │  run_baseline_lammps()              │
    │  └─ Compute LAMMPS checkpoint hash  │
    │     baseline_lammps_checkpoint_hash │
    │                                     │
    │  run_baseline_resnet()              │
    │  └─ Compute ResNet checkpoint hash  │
    │     baseline_resnet_checkpoint_hash │
    │                                     │
    │  run_baseline_hdf5()                │
    │  └─ Compute HDF5 file hash          │
    │     baseline_hash                   │
    │                                     │
    │  ▼ save_baseline_hashes() [NEW]     │
    │                                     │
    └────────────┬────────────────────────┘
                 │
                 ▼ Write to disk
    ┌────────────────────────────────────┐
    │ baseline_hashes.json               │
    │ ├─ baseline_hash                   │
    │ ├─ baseline_lammps_checkpoint_hash │
    │ └─ baseline_resnet_checkpoint_hash │
    └────────┬───────────────────────────┘
             │
             │ (File persisted on disk)
             │
             ▼
             ~~~~~~~~~~~~~~~ PROCESS BOUNDARY ~~~~~~~~~~~~~~~
             │
             ▼
    ┌────────────────────────────────────┐
    │ PHASE 7: SILENT CORRUPTION         │
    │                                    │
    │ ▲ load_baseline_hashes() [NEW]     │
    │ │                                  │
    │ Read from disk                     │
    │ ├─ baseline_hash                   │
    │ ├─ baseline_lammps_checkpoint_hash │
    │ └─ baseline_resnet_checkpoint_hash │
    │                                    │
    │ For each workload with faults:     │
    │ ├─ Compute result hash             │
    │ ├─ Compare: result vs baseline     │
    │ └─ Detect corruption if mismatch   │
    │                                    │
    └────────────────────────────────────┘
```

## Method Signatures

### save_baseline_hashes()
```python
def save_baseline_hashes(self) -> bool:
    """
    Save baseline hashes to JSON file for cross-phase reference.
    
    Saves:
    - baseline_hash (HDF5)
    - baseline_lammps_checkpoint_hash
    - baseline_resnet_checkpoint_hash
    - baseline_lammps_elapsed_ms
    - baseline_resnet_elapsed_ms
    
    File: /home/anila/test_results/baseline_hashes.json
    Returns: True if successful, False on error
    """
```

### load_baseline_hashes()
```python
def load_baseline_hashes(self) -> bool:
    """
    Load baseline hashes from JSON file for corruption detection.
    
    Restores instance variables from saved baseline_hashes.json
    Logs detailed information about loaded hashes
    Gracefully handles missing file
    
    Returns: True if loaded successfully, False if file not found/error
    """
```

## File Structure

### Before Fix
```
/home/anila/test_results/
├── test_results_baseline.json        (Phase 1 results)
├── test_results_silent_corruption.json (Phase 7 results)
└── ... other files
    
Note: No baseline_hashes.json!
```

### After Fix
```
/home/anila/test_results/
├── test_results_baseline.json        (Phase 1 results)
├── test_results_silent_corruption.json (Phase 7 results)
├── baseline_hashes.json              ✅ NEW FILE
│   ├─ baseline_hash
│   ├─ baseline_lammps_checkpoint_hash
│   └─ baseline_resnet_checkpoint_hash
└── ... other files
```

## Comparison Matrix

```
┌────────────────────┬─────────────┬───────────────────┐
│ Aspect             │ Before Fix  │ After Fix         │
├────────────────────┼─────────────┼───────────────────┤
│ HDF5 Corruption    │ DETECTED ✓  │ DETECTED ✓        │
│ LAMMPS Corruption  │ MISSED ✗    │ DETECTED ✓        │
│ ResNet Corruption  │ MISSED ✗    │ DETECTED ✓        │
│ Cross-Phase Data   │ LOST ✗      │ PERSISTED ✓       │
│ Performance Impact │ Baseline    │ +~7ms             │
│ Error Handling     │ Basic       │ Graceful ✓        │
│ Logging            │ Minimal     │ Detailed ✓        │
└────────────────────┴─────────────┴───────────────────┘
```

## Test Workflow

```
STEP 1: Run Baseline Phase
┌──────────────────────────────────────┐
│ python3 test_harness.py baseline    │
│                                     │
│ ✓ Compute hashes                   │
│ ✓ save_baseline_hashes()           │
│ → Creates baseline_hashes.json     │
└──────────────────────────────────────┘

STEP 2: Verify File Created
┌──────────────────────────────────────┐
│ ls /home/anila/test_results/        │
│ baseline_hashes.json               │ ✓
└──────────────────────────────────────┘

STEP 3: Run Silent Corruption Phase
┌──────────────────────────────────────┐
│ python3 test_harness.py             │
│ silent-corruption                   │
│                                     │
│ ✓ load_baseline_hashes()           │
│ ✓ Compare hashes                   │
│ ✓ Detect corruption                │
└──────────────────────────────────────┘

STEP 4: Verify Results
┌──────────────────────────────────────┐
│ cat test_results_                   │
│ silent_corruption.json              │
│                                     │
│ hash_mismatch: true ✓              │
│ silent_failure: true ✓             │
└──────────────────────────────────────┘
```

## Integration Points

```
orchestrate_tests.sh
├── Calls Phase 1
│   └─ test_harness.py baseline
│       └─ run_phase1_baseline()
│           ├─ Compute hashes
│           └─ save_baseline_hashes() ← [NEW]
│
└── Calls Phase 7
    └─ test_harness.py silent-corruption
        └─ run_phase7_silent_corruption()
            ├─ load_baseline_hashes() ← [NEW]
            └─ Detect corruption using loaded hashes
```

## Code Location Map

```
test_harness.py (Main file modified)

149-171     save_baseline_hashes() method [NEW]
173-199     load_baseline_hashes() method [NEW]

893         Call save_baseline_hashes() [ADDED]
2102        Call load_baseline_hashes() [ADDED]

2173        Where warning occurred (now fixed)
2250        Where warning occurred (now fixed)
```
