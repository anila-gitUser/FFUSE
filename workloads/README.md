# Workloads Directory

This directory contains training scripts and helper functions for different workloads used in the fault injection testing framework.

## Structure

### ResNet-50 Workload

**Files:**
- `resnet_train.py` - Standalone script for training ResNet-50 on CIFAR-10
- `resnet_helper.py` - Helper functions for environment setup, configuration, and analysis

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

### LAMMPS Workload

**Files:**
- `lammps_input.lj` - LAMMPS input template for Lennard-Jones fluid simulation
- `lammps_helper.py` - Helper functions for environment setup, simulation execution, and analysis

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