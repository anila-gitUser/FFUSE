================================================================================
DEBUGGING WORKFLOW: Tracing Control Flow Through Test Suite
================================================================================

OBJECTIVE: Trace control flow from:
  1. ./test_results/orchestrate_tests.sh (bash)
  2. ./test_results/test_harness.py (python)
  3. passthrough.c (C FUSE module)

================================================================================
CONTROL FLOW OVERVIEW
================================================================================

orchestrate_tests.sh → test_harness.py → FUSE operations → passthrough.c

       ↓                        ↓                       ↓
   [BASH]                 [PYTHON]                [C/FUSE]
   Orchestrator         Test Harness          Fault Injector
   Setup/Mount           Test Execution        Read/Write Hooks

================================================================================
PHASE 1: BASH SCRIPT DEBUGGING (orchestrate_tests.sh)
================================================================================

1. ENABLE BASH DEBUG MODE
   ----------------------
   Add at line 2 (after shebang):
     set -x  # Enable debug mode (prints every command before execution)
     set -v  # Verbose mode (prints shell input lines as they are read)

   Or run with:
     bash -x ./test_results/orchestrate_tests.sh baseline

2. TRACE FUSE STARTUP
   ------------------
   Key location: start_fuse() function (line 94-156)

   Adds these trace statements:
     echo "[TRACE] About to start FUSE with config: $config_file" >&2
     echo "[TRACE] FI_CONFIG_PATH=$FI_CONFIG_PATH" >&2

   Verify line 141-142:
     ./passthrough -f -d -o modules=subdir,subdir="${BACKING_DIR}" "${FUSE_MOUNT}" \
         > "${RESULTS_DIR}/logs/fuse.log" 2>&1 &

   The `-f` flag keeps FUSE in foreground
   The `-d` flag enables debug output
   Output is redirected to ${RESULTS_DIR}/logs/fuse.log

3. TRACE PYTHON EXECUTION
   ----------------------
   Key locations calling test_harness.py:
     - Line 189: run_tests() function
     - Line 254: run_single_phase() function
     - Line 326: run_all_phases() function

   Add bash tracing:
     echo "[TRACE] Calling test_harness.py with phase: $test_phase" >&2
     python3 "${WORKSPACE}/test_results/test_harness.py" "$test_phase" 2>&1 | tee "${RESULTS_DIR}/logs/test_execution_${phase}.log"

================================================================================
PHASE 2: PYTHON TEST HARNESS DEBUGGING (test_harness.py)
================================================================================

1. ENABLE PYTHON DEBUGGING
   -----------------------
   Add at line 3 (after docstring):
     import sys
     import logging
     logging.basicConfig(level=logging.DEBUG, format='%(levelname)s:%(name)s:%(message)s')

2. TRACE FILE OPERATIONS
   ----------------------
   Key function: run_h5dump() (lines 144-178)

   Add debug logging:
     def run_h5dump(self, filepath: str, timeout: int = 30) -> dict:
         logging.debug(f"[TRACE] h5dump called on: {filepath}")
         logging.debug(f"[TRACE] File exists: {os.path.exists(filepath)}")
         logging.debug(f"[TRACE] Mount path: {self.mount_dir}")
         try:
             start_time = time.time()
             result = subprocess.run(
                 ["h5dump", "-A", filepath],
                 capture_output=True,
                 text=True,
                 timeout=timeout
             )
             elapsed_ms = (time.time() - start_time) * 1000
             logging.debug(f"[TRACE] h5dump exit_code: {result.returncode}")
             logging.debug(f"[TRACE] h5dump elapsed: {elapsed_ms:.2f}ms")
             logging.debug(f"[TRACE] h5dump stdout length: {len(result.stdout)}")
             logging.debug(f"[TRACE] h5dump stderr: {result.stderr}")

3. TRACE CONTROL FLOW TRANSITIONS
   -------------------------------
   Look for these specific function calls that trigger FUSE operations:

   a) Phase 1 Baseline (line 259):
        result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
        ↓ This triggers passthrough.c → read operation

   b) Phase 2 Errors (line 316):
        result = self.run_h5dump(str(test_file))
        ↓ This triggers passthrough.c → error injection

   c) Phase 3 Short I/O (line 382):
        result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
        ↓ This triggers passthrough.c → short read/write

4. TRACE CONFIG RELOAD
   --------------------
   Key function: reload_fuse_config() (lines 70-91)

   Add debug logging:
     def reload_fuse_config(self) -> None:
         logging.debug("[TRACE] Attempting to reload FUSE config")
         try:
             result = subprocess.run(
                 ["pgrep", "-f", "passthrough"],
                 capture_output=True,
                 text=True
             )
             if result.returncode == 0 and result.stdout.strip():
                 pids = result.stdout.strip().split('\n')
                 for pid in pids:
                     logging.debug(f"[TRACE] Found FUSE PID: {pid}")
                     os.kill(int(pid), signal.SIGHUP)
                     logging.debug(f"[TRACE] Sent SIGHUP to PID: {pid}")
                     time.sleep(0.1)

================================================================================
PHASE 3: C CODE DEBUGGING (passthrough.c)
================================================================================

1. ENABLE FUSE DEBUG OUTPUT
   ------------------------
   The bash script already passes `-d` flag to passthrough (line 141):
     ./passthrough -f -d -o modules=subdir,subdir="${BACKING_DIR}" "${FUSE_MOUNT}"

   This enables FUSE library debug output showing all operations

2. ADD CUSTOM TRACE STATEMENTS
   ---------------------------
   Add at the beginning of key functions:

   In main() after parse_fault_injection_config():
     fprintf(stderr, "[TRACE] passthrough.c initialized with config: %s\n", getenv("FI_CONFIG_PATH"));

   In passthrough_read() or similar read operation:
     fprintf(stderr, "[TRACE] READ operation triggered: path=%s, size=%zd\n", path, size);

   In passthrough_write() or similar write operation:
     fprintf(stderr, "[TRACE] WRITE operation triggered: path=%s, size=%zd\n", path, size);

3. TRACE FAULT INJECTION
   ---------------------
   Around line 69 (parse_fault_injection_config function):
     fprintf(stderr, "[TRACE] Loading config from: %s\n", config_path);

   After loading each parameter (e.g., after line 112):
     fprintf(stderr, "[TRACE] fi_delay_ms=%d, fi_fail_rate=%d\n", fi_delay_ms, fi_fail_rate);

4. TRACE SIGHUP HANDLER
   ---------------------
   In sighup_handler() (line 184-195):
     fprintf(stderr, "[TRACE] SIGHUP received, reloading config\n");
     fprintf(stderr, "[TRACE] Active config path: %s\n", active_config_path);

================================================================================
PHASE 4: INTEGRATED TRACE WORKFLOW
================================================================================

STEP 1: Create trace script
----------------------------
Save as: trace_execution.sh

```bash
#!/bin/bash
set -x
set -v

echo "========================================="
echo "TRACING CONTROL FLOW"
echo "========================================="

# Clear previous logs
rm -f /home/anila/test_results/logs/*.log

# Start FUSE with debug flags
echo "[TRACE] Step 1: Starting FUSE"
export FI_CONFIG_PATH="/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/config/args_baseline.json"
cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse

./passthrough -f -d -o modules=subdir,subdir=/home/anila/fuse_test/backing /home/anila/fuse_test/mount \
    > /home/anila/test_results/logs/fuse_debug.log 2>&1 &
FUSE_PID=$!

echo "[TRACE] FUSE PID: $FUSE_PID"
sleep 2

# Verify mount
if mountpoint -q /home/anila/fuse_test/mount; then
    echo "[TRACE] FUSE mounted successfully"
else
    echo "[TRACE] ERROR: FUSE mount failed"
    exit 1
fi

# Run test harness with tracing
echo "[TRACE] Step 2: Running test_harness.py"
cd /home/anila/test_results
python3 -c "
import sys
sys.path.insert(0, '/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse')
import logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s [%(levelname)s] %(message)s')

# Import and run
from test_results.test_harness import TestHarness
harness = TestHarness()
harness.run_phase1_baseline()
" 2>&1 | tee /home/anila/test_results/logs/test_harness_trace.log

# Cleanup
echo "[TRACE] Step 3: Cleanup"
sudo umount /home/anila/fuse_test/mount
kill $FUSE_PID 2>/dev/null

echo "[TRACE] Trace complete. Check logs:"
echo "  - /home/anila/test_results/logs/fuse_debug.log"
echo "  - /home/anila/test_results/logs/test_harness_trace.log"
```

STEP 2: Analyze trace output
-----------------------------
Run the trace and examine logs:

1. FUSE operations in fuse_debug.log:
   Look for: "unique:" lines showing FUSE request/response pairs
   Look for: "[TRACE]" markers from passthrough.c

2. Python trace in test_harness_trace.log:
   Look for: "[TRACE]" markers from test_harness.py
   Look for: h5dump subprocess calls

3. Search for control flow transitions:
   grep -n "READ operation" fuse_debug.log
   grep -n "h5dump called" test_harness_trace.log

================================================================================
PHASE 5: SPECIFIC TRACE POINTS
================================================================================

These are the exact locations to add traces to see control transitions:

BASH → PYTHON:
-------------
File: orchestrate_tests.sh
Line: 189, 254, or 326
Code: python3 "${WORKSPACE}/test_results/test_harness.py" "$test_phase"
Add Before: echo "[TRACE][BASH→PYTHON] Calling test_harness.py with: $test_phase" >&2

PYTHON → FUSE (READ):
--------------------
File: test_harness.py
Line: 259, 316, 382, 438, 508, 579, 663, 753, 659, 753
Code: result = self.run_h5dump(str(filepath))
Add Before: logging.debug(f"[TRACE][PYTHON→FUSE] About to call h5dump on: {filepath}")

FUSE → C (READ):
---------------
File: passthrough.c (need to find read/write operation handlers)
Typically function names like: xmp_read, ops.read, or similar
Add at start: fprintf(stderr, "[TRACE][FUSE→C] READ handler: path=%s\n", path);

C → FAULT INJECTION:
-------------------
File: passthrough.c
Location: In read/write handlers before calling actual read/write
Add: fprintf(stderr, "[TRACE][C→FAULT] Checking fault injection for operation\n");

================================================================================
PHASE 6: USING SYSTEM TOOLS FOR TRACING
================================================================================

1. TRACE SYSTEM CALLS
   -------------------
   Use strace to trace system calls from test_harness.py:

   strace -f -e trace=openat,read,write,ioctl -o trace.log \
       python3 ./test_results/test_harness.py baseline

2. TRACE FUSE OPERATIONS
   ----------------------
   Use fuse-trace or monitor /sys/fs/fuse/connections:

   sudo cat /sys/fs/fuse/connections/*/dev
   sudo cat /sys/fs/fuse/connections/*/waiting

3. TRACE FILE ACCESS
   -------------------
   Use inotify to watch file access:

   inotifywait -m -r /home/anila/fuse_test/mount/

================================================================================
SUMMARY: CONTROL FLOW PATHS
================================================================================

Path 1: Baseline Read
--------------------
orchestrate_tests.sh:714 (run_single_phase "baseline")
  ↓
orchestrate_tests.sh:254 (call test_harness.py)
  ↓
test_harness.py:879 (main → run_phase1_baseline)
  ↓
test_harness.py:259 (create_baseline_file → run_h5dump)
  ↓
[Python] subprocess.run(["h5dump", "-A", filepath])
  ↓
[FUSE] Filesystem operation (open/read)
  ↓
[C] passthrough.c → read handler function
  ↓
[C] Fault injection check (baseline: no faults)
  ↓
[C] Actual read syscall to backing file

Path 2: Error Injection
----------------------
orchestrate_tests.sh:881 (run_phase2_single_errors)
  ↓
test_harness.py:308 (update_error_code_config)
  ↓
test_harness.py:83 (os.kill(pid, SIGHUP))
  ↓
[C] passthrough.c:184 (sighup_handler)
  ↓
[C] passthrough.c:190 (parse_fault_injection_config)
  ↓
test_harness.py:316 (run_h5dump)
  ↓
[FUSE] Filesystem operation
  ↓
[C] passthrough.c → read handler
  ↓
[C] Fault injection: return error_code instead of actual read

================================================================================
QUICK START COMMAND
================================================================================

To see the control flow immediately:

Terminal 1:
  cd /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse
  ./passthrough -f -d -o modules=subdir,subdir=/home/anila/fuse_test/backing \
      /home/anila/fuse_test/mount 2>&1 | tee fuse_trace.log

Terminal 2:
  cd /home/anila/test_results
  python3 -c "
import logging
logging.basicConfig(level=logging.DEBUG)
import sys
sys.path.insert(0, '/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse')
from test_results.test_harness import TestHarness
harness = TestHarness()
harness.run_phase1_baseline()
" 2>&1 | tee python_trace.log

Then search for:
  grep "TRACE" fuse_trace.log
  grep "TRACE" python_trace.log

================================================================================
END OF WORKFLOW
================================================================================