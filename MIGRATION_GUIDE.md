PATHS_MIGRATION_GUIDE.md" rel="nofollow">MIGRATION_GUIDE.md</a></li>
</ul>
    </div>
</div>

## Environment Setup

The repository uses environment variables for flexible path configuration:

```bash
# Optional: Set custom paths (uses defaults if not set)
export FAULT_INJECTION_RESULTS_DIR=/custom/path/results
export FAULT_INJECTION_MOUNT_DIR=/tmp/fuse_mount_test

# Or use the built-in defaults
# Default results directory: ./test_results  
# Default FUSE mount: /tmp/fuse_mount_test
```

See [ENVIRONMENT_SETUP.md](docs/ENVIRONMENT_SETUP.md) for detailed configuration.

## Default Directory Structure

```
fault_injection_fuse/
├── config/
│   └── paths.py              # Centralized path management
├── test_results/             # Test results (default location)
├── graphs/                   # Generated visualizations
├── workloads/                # Test workloads (LAMMPS, ResNet-50)
├── scripts/                  # Automation scripts
└── docs/                     # Documentation
```

## Examples
PATHS_MIGRATION_GUIDE.md" rel="nofollow">MIGRATION_GUIDE.md</a></li>
</ul>
</details>
</div>

<div align="right">
  <sub>Designed for HPC and AI workload fault testing</sub>
</div>