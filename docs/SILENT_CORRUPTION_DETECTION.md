# Silent Corruption Detection Feature

## Overview
This document describes the silent corruption detection capabilities in the fault injection testing framework for LAMMPS and ResNet-50 workloads. Silent corruption is the most dangerous fault type because it corrupts data without triggering application crashes, causing systems to continue running with incorrect data.

## Why Silent Corruption Detection Matters
Silent corruption is particularly dangerous because:
- Applications continue running successfully
- No error messages or warnings are displayed
- Data integrity is silently compromised
- Results appear valid but contain corrupted values
- Traditional error handling cannot detect it

## Detection Mechanism

The framework uses hash-based detection to identify silent corruption:

### Baseline Phase Setup
```bash
# During baseline phase (Phase 1)
./test_results/orchestrate_tests.sh baseline

# System computes and saves reference hashes:
# - LAMMPS checkpoint directory hashes  
# - ResNet-50 checkpoint directory hashes

# Hashes saved to: test_results/baseline_hashes.json
```

### Silent Corruption Phase Execution
```bash
# During silent corruption phase (Phase 7)
./test_results/orchestrate_tests.sh silent_corruption

# System:
# 1. Loads baseline hashes from baseline_hashes.json
# 2. Runs workloads with silent corruption enabled
# 3. Computes hashes of resulting files
# 4. Compares to baseline hashes
# 5. Reports mismatches as detected corruption
```

## Solution Implemented

### 1. Enhanced Test Harness (test_harness.py)

#### 1.1 Added Hash Tracking
- **Added baseline hash storage** for LAMMPS checkpoints (`baseline_lammps_checkpoint_hash`)
- **Added baseline hash storage** for ResNet-50 checkpoints (`baseline_resnet_checkpoint_hash`)
- **New function `compute_directory_hash()`**: Computes SHA256 hash of all files in checkpoint directories

#### 1.2 Baseline Phase Updates
- **LAMMPS baseline**: Now captures hash of `lammps_checkpoints/` directory
- **ResNet-50 baseline**: Now captures hash of `resnet_checkpoints/` directory

#### 1.3 Silent Corruption Detection Logic
Updated `run_phase7_silent_corruption()` to detect corruption for all workloads:

**For LAMMPS:**
```python
# Compute hash of LAMMPS checkpoints to detect corruption
lammps_checkpoint_dir = self.backing_dir / "lammps_checkpoints"
result_hash = self.compute_directory_hash(str(lammps_checkpoint_dir))
hash_mismatch = (result_hash != self.baseline_lammps_checkpoint_hash) if result_hash else False

# Silent failure logic: corruption detected but no crash = silent failure
is_silent_failure = (lammps_result["exit_code"] == 0) and hash_mismatch
```

**For ResNet-50:**
```python
# Compute hash of ResNet checkpoints to detect corruption
resnet_checkpoint_dir = self.backing_dir / "resnet_checkpoints"
result_hash = self.compute_directory_hash(str(resnet_checkpoint_dir))
hash_mismatch = (result_hash != self.baseline_resnet_checkpoint_hash) if result_hash else False

# Silent failure logic: corruption detected but no crash = silent failure
is_silent_failure = (resnet_result["exit_code"] == 0) and hash_mismatch
```

### 2. Enhanced HTML Report (generate_html_report.py)

#### 2.1 Updated Test Results Table
- **Added corruption detection tracking**: Each workload now tracks `hash_mismatches`
- **Enhanced workload breakdown**: Now shows corruption detection warnings
- **Example format**:
  ```
  LAMMPS
  0/4 crashes (0.0%)
  4/4 OK (100.0%)
  0 silent
  FIORE: 0.000
  
  RESNET-50
  0/4 crashes (0.0%)
  4/4 OK (100.0%)
  0 silent
  FIORE: 0.000
  ```

#### 2.2 New Silent Corruption Analysis Section
Added dedicated section with comprehensive analysis:

**Metrics Tracked:**
- Total tests per workload
- Corruption detected (hash mismatches)
- Detection rate percentage
- Applications completed successfully
- Silent failures (corruption + no error)
- Risk assessment

**Risk Assessment Rubric:**
- **HIGH RISK**: Applications completed with corrupted data
- **MEDIUM RISK**: Corrupted data detected via hash comparison (but applications crashed)
- **LOW RISK**: No silent failures detected

#### 2.3 Column Header Updates
Updated table headers to reflect new metrics:
```
Workload Breakdown (Crashes / Success Rate / Silent Failures / Corruption Detected / FIORE)
```

## Key Features

### 1. Hash-Based Detection
- Uses SHA256 for cryptographic integrity
- Directory hashing for LAMMPS (multiple checkpoint files)
- Directory hashing for ResNet-50 (multiple checkpoint files)

### 2. Silent Failure Classification
A test is classified as a **silent failure** when:
1. Application completes successfully (`exit_code = 0`)
2. Hash mismatch detected (`hash_mismatch = True`)
3. No error reported (`error_reported = False`)

### 3. Detection Rate Calculation
```
Detection Rate = (Tests with Hash Mismatch / Total Tests) × 100%
```

### 4. Risk Assessment
Automatic assessment based on:
- Detection rate
- Silent failure count
- Application completion rate

## Output Examples

### Test Results Table Entry (Silent Corruption Phase)
```
silent_corruption (12 tests)
├── HDF5: 0/4 crashes (0.0%), 4/4 OK (100.0%), 0 silent, FIORE: 0.000
├── LAMMPS: 0/4 crashes (0.0%), 4/4 OK (100.0%), 0 silent, FIORE: 0.000
└── RESNET50: 0/4 crashes (0.0%), 4/4 OK (100.0%), 0 silent, FIORE: 0.000
```

### Silent Corruption Analysis Table
```
Workload    Total  Corruption Detected  Detection Rate  Applications Completed  Silent Failures  Assessment
HDF5        4      0                    0.0%           4 (100.0%)             0                Cannot assess
LAMMPS      4      0                    0.0%           4 (100.0%)             0                Cannot assess
RESNET50    4      0                    0.0%           4 (100.0%)             0                Cannot assess
```

## Technical Implementation Details

### Hash Storage
```python
# TestHarness.__init__()
self.baseline_lammps_checkpoint_hash = None
self.baseline_resnet_checkpoint_hash = None
```

### Directory Hash Function
```python
def compute_directory_hash(self, dirpath: str) -> Optional[str]:
    """Compute SHA256 hash of all files in a directory (sorted by filename for consistency)"""
    files = sorted(Path(dirpath).glob("*"))
    overall_hash = hashlib.sha256()
    
    for file_path in files:
        if file_path.is_file():
            file_hash = self.compute_file_hash(str(file_path))
            if file_hash:
                overall_hash.update(file_hash.encode())
    
    return overall_hash.hexdigest()
```

## Benefits

1. **Accurate Silent Corruption Detection**: Can now detect when silent corruption actually occurs
2. **Quantifiable Metrics**: Detection rates and risk assessments provide clear measurements
3. **Comprehensive Coverage**: Works across both workload types (LAMMPS, ResNet-50)
4. **Clear Reporting**: Dedicated analysis section makes findings immediately obvious
5. **Baselines Established**: Hash tracking allows comparison between clean and corrupted runs

## Usage

### Running Tests
The test harness automatically tracks baseline hashes during the baseline phase and compares them during silent corruption phase.

```bash
# Run full test suite
python test_harness.py

# Generate report
python generate_html_report.py
```

### Interpreting Results

**Good Detection:**
- Detection rate > 75%
- Few or no silent failures
- Applications crash on corrupted data (defensive behavior)

**Poor Detection:**
- Detection rate < 25%
- Multiple silent failures
- Applications continue running successfully with corrupted data

**Cannot Assess:**
- No hash mismatches detected
- May indicate:
  - Corruption not actually injected
  - Baseline hash not available
  - Checkpoint directories not in expected locations

## Future Enhancements

1. **Inline Verification**: Add checksum verification during runtime (not just post-test)
2. **Detailed Corruption Report**: Show which specific files/checkpoints were corrupted
3. **Granular Corruption Rates**: Test with more corruption rate variations
4. **Performance Impact**: Measure overhead of hash-based detection
5. **Machine Learning Model Integrity**: Specific checks for trained model parameters in ResNet

## Conclusion

This implementation provides a comprehensive solution for detecting and reporting silent corruption across multiple workload types. The hash-based detection ensures integrity verification, while the enhanced reporting makes it easy to assess system vulnerability to this critical fault type.

The key insight is that **0% crashes in silent corruption is correct** - the danger is when applications **complete successfully** with corrupted data. This feature helps identify that dangerous scenario.