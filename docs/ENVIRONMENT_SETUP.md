# Environment Variables Configuration

This repository uses environment variables for flexible path configuration. These make the code portable across different systems and environments.

## Core Environment Variables

### `FAULT_INJECTION_RESULTS_DIR`
- **Purpose**: Directory where test results are stored
- **Default**: `<project_root>/test_results`
- **Example**: 
  ```bash
  export FAULT_INJECTION_RESULTS_DIR=/home/user/test_results
  ```

### `FAULT_INJECTION_MOUNT_DIR`  
- **Purpose**: Directory where FUSE filesystem is mounted for testing
- **Default**: `/tmp/fuse_mount_test`
- **Example**:
  ```bash
  export FAULT_INJECTION_MOUNT_DIR=/home/user/fuse_test/mount
  ```

## Setup Instructions

### Quick Setup
```bash
# Clone the repository
git clone https://github.com/yourusername/fault_injection_fuse.git
cd fault_injection_fuse

# Optional: Set custom paths (uses defaults if not set)
export FAULT_INJECTION_RESULTS_DIR=/home/user/test_results
export FAULT_INJECTION_MOUNT_DIR=/home/user/fuse_test/mount

# Run tests or scripts
./test_results/orchestrate_tests.sh all
```

### Using `.env` file (Optional)
Create a `.env` file in the project root:
```bash
FAULT_INJECTION_RESULTS_DIR=/home/user/test_results
FAULT_INJECTION_MOUNT_DIR=/home/user/fuse_test/mount
```

Then load it in your Python scripts:
```python
from dotenv import load_dotenv
load_dotenv()  # Load .env file
```

## Path Configuration

The `config/paths.py` file provides centralized path management:

```python
from config.paths import (
    get_project_root,
    get_test_results_dir,
    get_fuse_mount_path,
    get_merged_results_path
)

# Example usage
results_dir = get_test_results_dir()
mount_point = get_fuse_mount_path()
merged_file = get_merged_results_path()
```

## Default Directory Structure

```
fault_injection_fuse/
├── config/
│   └── paths.py           # Path management
├── test_results/          # Test results (default)
│   ├── test_results_merged.json
│   ├── research_findings.json
│   └── report.html
├── workloads/             # Test workloads
│   ├── hdf5_test.py
│   └── pytorch_test.py
└── docs/                  # Documentation
```

## Usage Examples

### Basic Usage
```bash
# Use default paths
./test_results/orchestrate_tests.sh all

# Results will be in: ./test_results/
```

### Custom Paths
```bash
# Set custom paths
export FAULT_INJECTION_RESULTS_DIR=/home/user/my_tests
export FAULT_INJECTION_MOUNT_DIR=/home/user/my_mount

# Run tests - results will be in custom location
./test_results/orchestrate_tests.sh all

# Results will be in: /home/user/my_tests/
```

### Python Script Usage
```python
from config.paths import get_test_results_dir, get_fuse_mount_path

# Get paths
results_dir = get_test_results_dir()
mount_dir = get_fuse_mount_path()

# Use in your code
print(f"Results will be saved to: {results_dir}")
print(f"FUSE will mount at: {mount_dir}")
```

## Migration from Hardcoded Paths

If you're migrating from an older version with hardcoded paths:

### Option 1: Move data to default location
```bash
# Create default directory
mkdir -p test_results

# Move existing data
mv /old/path/to/results/* test_results/
```

### Option 2: Set environment variable
```bash
# Keep data in old location, update environment
export FAULT_INJECTION_RESULTS_DIR=/old/path/to/results
```

### Option 3: Symlink to default location
```bash
# Create symlink for compatibility
ln -s /old/path/to/results test_results
```

## Container/Docker Usage

For Docker environments, expose directories as volumes and set environment variables:

```bash
docker run -v /home/user/test_results:/results \
  -v /home/user/fuse_test:/mount \
  -e FAULT_INJECTION_RESULTS_DIR=/results \
  -e FAULT_INJECTION_MOUNT_DIR=/mount \
  fault-injection-fuse:latest
```

## Troubleshooting

### Path Not Found Errors
```bash
# Check current settings
echo "Results dir: $FAULT_INJECTION_RESULTS_DIR"
echo "Mount dir: $FAULT_INJECTION_MOUNT_DIR"

# Set to defaults
export FAULT_INJECTION_RESULTS_DIR=./test_results
export FAULT_INJECTION_MOUNT_DIR=/tmp/fuse_mount_test
```

### Permission Issues
```bash
# Check directory permissions
ls -la test_results/

# Fix permissions if needed
chmod 755 test_results
chmod 644 test_results/*.json
```

### Directory Creation
```bash
# Create directories if they don't exist
mkdir -p test_results/logs
mkdir -p /home/user/fuse_test/mount
mkdir -p /home/user/fuse_test/backing
```

## Best Practices

1. **Set paths before running tests**: Always set environment variables before executing test scripts
2. **Use absolute paths**: Prefer absolute paths (`/home/user/...`) over relative paths
3. **Document custom paths**: Keep track of custom paths for reproducible results
4. **Check directory permissions**: Ensure the test results directory is writable
5. **Use configuration files**: For complex setups, consider using `.env` files

## Verification

Test your path configuration:
```bash
# Verify environment variables are set
echo "Results dir: $FAULT_INJECTION_RESULTS_DIR"
echo "Mount dir: $FAULT_INJECTION_MOUNT_DIR"

# Test Python path functions
python -c "from config.paths import get_test_results_dir; print(get_test_results_dir())"

# Check directory exists and is writable
test -d "$FAULT_INJECTION_RESULTS_DIR" && echo "OK" || echo "Create directory"
```

## Advanced Configuration

### Multiple Test Runs with Different Paths
```bash
# Run test suite with different configurations
for i in {1..3}; do
    export FAULT_INJECTION_RESULTS_DIR=/home/user/test_results/run_$i
    mkdir -p "$FAULT_INJECTION_RESULTS_DIR"
    ./test_results/orchestrate_tests.sh all
done
```

### Temporary Paths
```bash
# Use temporary directory for one-off tests
export FAULT_INJECTION_RESULTS_DIR=$(mktemp -d)
export FAULT_INJECTION_MOUNT_DIR=$(mktemp -d)

# Run tests
./test_results/orchestrate_tests.sh all

# Cleanup (optional)
rm -rf "$FAULT_INJECTION_RESULTS_DIR" "$FAULT_INJECTION_MOUNT_DIR"
```