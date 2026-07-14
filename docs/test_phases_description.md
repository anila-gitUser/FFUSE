# Fault Injection Test Phases

## Workflow Overview

The orchestrator runs a 7-phase fault-injection workflow that mounts the FUSE passthrough filesystem, executes the HPC and AI workloads against the mounted path, records results, and writes phase-specific artifacts.

```text
Setup environment
  → build the passthrough binary
  → mount FUSE for a chosen phase config
  → run LAMMPS and ResNet-50 workloads
  → save logs and results
  → unmount FUSE
  → repeat for the next phase
  → merge and analyze results
  → generate the final report
```

## Phase Summary

1. Phase 1: Baseline
   - No fault injection.
   - Establishes reference runtime and checkpoint behavior for LAMMPS and ResNet-50.
   - Config: config/args_baseline.json

2. Phase 2: Single Error Injection
   - Injects one POSIX error code per run.
   - Supported codes include EIO, EAGAIN, EINTR, ENOMEM, and ENOSPC.
   - Config: config/args_errors.json

3. Phase 3: Short I/O
   - Forces partial read/write behavior by returning fewer bytes than requested.
   - Uses short-byte scenarios such as 512, 1024, 2048, and 4096 bytes.
   - Config: config/args_short_io.json

4. Phase 4: Transient Errors
   - Applies transient failure rates such as 0.1, 0.25, 0.5, 0.75, and 0.9.
   - Config: config/args_transient.json

5. Phase 5: Cascading Faults
   - Combines multiple fault modes in one run.
   - Includes scenarios such as errors_plus_transient, errors_plus_short_io, and all_faults.
   - Config: config/args_cascading.json

6. Phase 6: Delayed Injection
   - Adds latency while keeping the workload running through the FUSE layer.
   - Uses delays of 5, 10, 25, and 50 ms.
   - Config: config/args_delayed_injection.json

7. Phase 7: Silent Corruption
   - Corrupts checkpoint-like outputs without surfacing a visible error to the application.
   - Uses corruption rates of 0.001, 0.01, 0.05, and 0.1.
   - Config: config/args_silent_corruption.json

## Workloads Covered

- LAMMPS: HPC molecular dynamics workload that writes HDF5-style checkpoints.
- ResNet-50: AI workload that writes PyTorch checkpoint files.

## Result Artifacts

The harness writes phase results and summaries into the test-results output area, including:

- test_results.json
- test_summary.json
- per-phase result files such as phase-specific JSON outputs produced by the orchestrator
- logs for each phase run

## Notes

This description reflects the behavior implemented in the current harness and config files rather than the earlier placeholder descriptions. The implementation currently focuses on LAMMPS and ResNet-50 as the workload pair for each phase.
