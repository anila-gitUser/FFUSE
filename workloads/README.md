# Workloads Directory

This directory contains scientific computing workloads for fault injection testing.

## Supported Workloads

### ResNet-50 (Deep Learning)

**Files:**
- `resnet_train.py` - Standalone script for training ResNet-50 on CIFAR-10
- `resnet_helper.py` - Helper functions for environment setup, configuration, and analysis

**Purpose:** Deep learning model training checkpoint I/O testing

**Usage:**
```python
from workloads.resnet_helper import check_environment, prepare_directories

# Check if PyTorch is available
env = check_environment()

# Prepare directories on FUSE mount
dirs = prepare_directories(mount_dir)
```

**Running directly:**
```bash
python3 workloads/resnet_train.py \
  --data-dir /path/to/cifar10/data \
  --checkpoint-dir /path/to/checkpoints \
  --batch-size 128 \
  --num-batches 100 \
  --checkpoint-interval 10 \
  --learning-rate 0.01
```

### LAMMPS (Molecular Dynamics)

**Files:**
- `lammps_input.lj` - LAMMPS input template for Lennard-Jones fluid simulation
- `lammps_helper.py` - Helper functions for environment setup, simulation execution, and analysis

**Purpose:** Molecular dynamics simulation checkpoint I/O testing

**Usage:**
```python
from workloads.lammps_helper import check_environment, create_input_file

# Check if LAMMPS is available
env = check_environment()

# Create LAMMPS input file from template
create_input_file(
    input_template='lammps_input.lj',
    output_path='in.lj.baseline',
    num_steps=1000,
    checkpoint_interval=100
)
```

## Integration with Test Harness

The main test harness (`test_results/test_harness.py`) imports these helper functions:

```python
from workloads.resnet_helper import (
    check_environment as check_resnet_environment,
    prepare_directories as prepare_resnet_directories,
    build_training_command,
    analyze_checkpoints as analyze_resnet_checkpoints,
    parse_training_output
)

from workloads.lammps_helper import (
    check_environment as check_lammps_environment,
    prepare_directories as prepare_lammps_directories,
    create_input_file,
    build_simulation_command,
    parse_simulation_output,
    analyze_checkpoints as analyze_lammps_checkpoints
)
```

## Fault Injection Testing

Each workload is tested through the 7-phase fault injection workflow:

1. **Baseline**: Normal operation without faults
2. **Error Injection**: POSIX error codes (EIO, EAGAIN, etc.)
3. **Short I/O**: Partial read/write operations
4. **Transient Errors**: Temporary failures with retries
5. **Cascading**: Multiple simultaneous fault types
6. **Delayed Injection**: High latency with faults
7. **Silent Corruption**: Data corruption without error reporting

## Silent Corruption Detection

Both workloads implement hash-based silent corruption detection:

- **LAMMPS**: Directory hash of checkpoint files
- **ResNet-50**: Directory hash of model checkpoint files
- **Detection**: Compare post-fault hashes against baseline hashes

## Results Interpretation

### LAMMPS Results
- **Crash**: Simulation terminates abnormally
- **Silent Failure**: Simulation completes with corrupted checkpoint
- **Detection**: Hash mismatch identifies corrupted checkpoints

### ResNet-50 Results  
- **Crash**: Training process terminates abnormally
- **Silent Failure**: Training completes with corrupted model
- **Detection**: Hash mismatch identifies corrupted models

## Configuration

### LAMMPS Configuration
- **Input File**: `lammps_input.lj`
- **Checkpoint Directory**: `lammps_checkpoints/`
- **Typical Checkpoint Sizes**: 10MB - 500MB depending on simulation scale

### ResNet-50 Configuration
- **Model**: ResNet-50 pretrained on ImageNet
- **Checkpoint Directory**: `resnet_checkpoints/`
- **Typical Checkpoint Sizes**: 100MB - 500MB depending on model parameters

## Adding New Workloads

To add a new workload:

1. Create a new script file (e.g., `new_workload.py`)
2. Create a helper file (e.g., `new_workload_helper.py`) with required functions:
   - `check_environment()` - Verify required software/tools are available
   - `prepare_directories()` - Set up required directories
   - Build/execution functions as needed
   - `analyze_output()` - Parse output and extract metrics
3. Import helpers in `test_harness.py`
4. Add test logic using helpers instead of inline strings
5. Update documentation and HTML report generation