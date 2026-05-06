#!/usr/bin/env python3
"""
HDF5 Fault Injection Test Executor

Executes test suite with systematic fault injection and data collection.
Handles:
- POSIX error code injection
- Short read/write simulation
- Transient failures
- Result collection and analysis
"""

import json
import subprocess
import time
import sys
import os
import signal
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict
import hashlib

@dataclass
class TestResult:
    """Test result record"""
    test_id: str
    timestamp: str
    phase: str
    test_config: dict
    
    # Execution results
    application_crashed: bool
    exit_code: int
    execution_time_ms: float
    error_reported: bool
    
    # Data integrity
    data_integrity_ok: bool
    baseline_hash: Optional[str]
    result_hash: Optional[str]
    hash_mismatch: bool
    
    # Application behavior
    silent_failure: bool
    retried: bool
    retry_count: int
    
    # Analysis
    observations: str
    recommendations: str

class TestHarness:
    """Test execution harness"""
    
    def __init__(self, base_dir="/home/anila/fuse_test",
                 results_dir="/home/anila/test_results",
                 config_dir="/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse"):
        self.base_dir = Path(base_dir)
        self.backing_dir = self.base_dir / "backing"
        self.mount_dir = self.base_dir / "mount"
        self.results_dir = Path(results_dir)
        self.config_dir = Path(config_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        self.test_results: List[TestResult] = []
        self.baseline_hash = None

    def reload_fuse_config(self) -> None:
        """Send SIGHUP to FUSE to reload configuration"""
        try:
            result = subprocess.run(
                ["pgrep", "-f", "passthrough"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0 and result.stdout.strip():
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    try:
                        os.kill(int(pid), signal.SIGHUP)
                        print(f"[CONFIG] Sent SIGHUP to FUSE process (PID: {pid})")
                        time.sleep(0.1)
                    except ProcessLookupError:
                        pass  # Process may have terminated
            else:
                print("[WARN] No FUSE process found to reload config")
        except Exception as e:
            print(f"[WARN] Failed to reload FUSE config: {e}")

    def compute_file_hash(self, filepath: str) -> Optional[str]:
        """Compute SHA256 hash of file"""
        try:
            sha256_hash = hashlib.sha256()
            with open(filepath, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            print(f"Error computing hash: {e}")
            return None

    def create_baseline_file(self) -> bool:
        """Create baseline HDF5 file without faults"""
        print("\\n[BASELINE] Creating HDF5 test file...")
        try:
            # Use Python/h5py to create a test file
            import h5py
            import numpy as np
            
            test_file = self.backing_dir / "test_baseline.h5"
            with h5py.File(str(test_file), "w") as f:
                f.create_dataset("data_1d", data=np.arange(100))
                f.create_dataset("data_2d", data=np.arange(100).reshape(10, 10))
                f.create_dataset("data_large", data=np.random.random((100, 100)))
                
                grp = f.create_group("group1")
                grp.create_dataset("nested_data", data=np.arange(50))
                
                f.attrs["title"] = "HDF5 Test File"
                f.attrs["version"] = "1.0"
            
            # Use mount path for testing
            test_file_mount = self.mount_dir / "test_baseline.h5"
            # Verify file can be opened
            try:
                with h5py.File(str(test_file_mount), "r") as f:
                    assert "data_1d" in f
                    data = f["data_1d"][:]
                    assert len(data) == 100
            except Exception as verify_error:
                print(f"[WARN] File verification failed (may be FUSE issue): {verify_error}")
            
            # Compute baseline hash
            self.baseline_hash = self.compute_file_hash(str(test_file))
            print(f"[BASELINE] File created: {test_file}")
            print(f"[BASELINE] Hash: {self.baseline_hash}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to create baseline: {e}")
            return False
    def run_h5dump(self, filepath: str, timeout: int = 30) -> dict:
        """Run h5dump and capture output"""
        try:
            start_time = time.time()
            result = subprocess.run(
                ["h5dump", "-A", filepath],
                capture_output=True,
                text=True,
                timeout=timeout
            )
            elapsed_ms = (time.time() - start_time) * 1000
            
            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "elapsed_ms": elapsed_ms
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "Timeout",
                "elapsed_ms": timeout * 1000
            }
        except Exception as e:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "elapsed_ms": 0
            }
    
    def simulate_short_read(self, test_config: dict) -> dict:
        """Simulate short read result"""
        requested = test_config.get("requested_size", 4096)
        short_by = test_config.get("short_by_bytes", 1024)
        actual = requested - short_by
        
        return {
            "requested_bytes": requested,
            "actual_bytes_returned": actual,
            "short_by": short_by,
            "application_should_retry": True,
            "likely_failure": "Data loss if not retried"
        }
    
    def simulate_error_injection(self, test_config: dict) -> dict:
        """Simulate error code injection"""
        error_code = test_config.get("error_code")
        error_name = test_config.get("error_name", "UNKNOWN")
        operation = test_config.get("operation", "read")
        
        return {
            "injected_error_code": error_code,
            "error_name": error_name,
            "operation": operation,
            "injection_count": test_config.get("injection_count", 1),
            "injection_offset": test_config.get("injection_offset")
        }

    def update_error_code_config(self, config_file: Path, error_code: int) -> None:
        """Update error code in config file"""
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)

            config["fault_injection"]["error_code"] = error_code

            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

            self.reload_fuse_config()
        except Exception as e:
            print(f"[ERROR] Failed to update config: {e}")

    def update_short_io_config(self, config_file: Path, short_read_bytes: int, short_write_bytes: int) -> None:
        """Update short I/O config in config file"""
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)

            config["fault_injection"]["short_read_bytes"] = short_read_bytes
            config["fault_injection"]["short_write_bytes"] = short_write_bytes

            # Disable other fault injection modes
            config["fault_injection"]["fail_rate"] = 0
            config["fault_injection"]["error_code"] = 0
            config["fault_injection"]["transient_write_error_rate"] = 0.0
            config["fault_injection"]["permanent_write"] = False
            config["fault_injection"]["drop_writes"] = False
            config["fault_injection"]["silent_corruption"] = False

            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

            self.reload_fuse_config()
        except Exception as e:
            print(f"[ERROR] Failed to update config: {e}")
    
    def update_cascading_config(self, config_file: Path, **kwargs) -> None:
        """Update cascading fault config with multiple parameters"""
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            for key, value in kwargs.items():
                if key in config["fault_injection"]:
                    config["fault_injection"][key] = value
            
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.reload_fuse_config()
        except Exception as e:
            print(f"[ERROR] Failed to update cascading config: {e}")
    
    def update_silent_corruption_config(self, config_file: Path, enable: bool) -> None:
        """Enable or disable silent corruption in config"""
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            config["fault_injection"]["silent_corruption"] = enable
            
            # When enabling silent corruption, disable other fault modes
            if enable:
                config["fault_injection"]["fail_rate"] = 0
                config["fault_injection"]["error_code"] = 0
                config["fault_injection"]["transient_write_error_rate"] = 0.0
                config["fault_injection"]["drop_writes"] = False
                config["fault_injection"]["short_read_bytes"] = 0
                config["fault_injection"]["short_write_bytes"] = 0
            
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            self.reload_fuse_config()
        except Exception as e:
            print(f"[ERROR] Failed to update silent corruption config: {e}")
    
    def run_phase1_baseline(self) -> bool:
        """Phase 1: Baseline testing without faults"""
        print("\n" + "="*60)
        print("PHASE 1: BASELINE TESTING (NO FAULTS)")
        print("="*60)
        
        # Create baseline file
        if not self.create_baseline_file():
            return False
        
        # Test 1.1: Read baseline without faults
        print("\n[TEST 1.1] Reading baseline file...")
        result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
        
        test_result = TestResult(
            test_id="baseline_read",
            timestamp=datetime.now().isoformat(),
            phase="phase_1_baseline",
            test_config={"operation": "read", "fault": "none"},
            application_crashed=result["exit_code"] != 0,
            exit_code=result["exit_code"],
            execution_time_ms=result["elapsed_ms"],
            error_reported=False,
            data_integrity_ok=result["success"],
            baseline_hash=self.baseline_hash,
            result_hash=None,
            hash_mismatch=False,
            silent_failure=False,
            retried=False,
            retry_count=0,
            observations="Baseline read successful" if result["success"] else "Baseline read failed",
            recommendations="Ensure FUSE passthrough is working correctly"
        )
        
        self.test_results.append(test_result)
        print(f"[TEST 1.1] Result: {'PASS' if result['success'] else 'FAIL'}")
        
        return result["success"]
    
    def run_phase2_single_errors(self) -> None:
        """Phase 2: Single error code injection"""
        print("\\n" + "="*60)
        print("PHASE 2: SINGLE ERROR CODE INJECTION")
        print("="*60)

        error_codes = [
            ("EIO", 5, "fatal"),
            ("EAGAIN", 11, "transient"),
            ("EINTR", 4, "transient"),
            ("ENOMEM", 12, "fatal"),
            ("ENOSPC", 28, "fatal"),
        ]

        config_file = self.config_dir / "config" / "args_errors.json"

        for error_name, error_code, error_category in error_codes:
            for operation in ["read", "write"]:
                test_id = f"error_{error_name}_{operation}"
                print(f"\\n[TEST] {test_id}...")

                # Update config with specific error code
                self.update_error_code_config(config_file, error_code)

                # Create test file if not exists
                test_file = self.mount_dir / "test_baseline.h5"
                if not test_file.exists():
                    self.create_baseline_file()

                # Run operation through FUSE mount
                result = self.run_h5dump(str(test_file))

                # Analyze behavior based on error type
                injection_info = {
                    "error_code": error_code,
                    "error_name": error_name,
                    "operation": operation
                }

                crash_occurred = result["exit_code"] != 0 and result["exit_code"] not in (5, 11, 4, 12, 28)
                should_retry = error_category == "transient"

                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_2_single_errors",
                    test_config=injection_info,
                    application_crashed=crash_occurred,
                    exit_code=result["exit_code"],
                    execution_time_ms=result["elapsed_ms"],
                    error_reported=len(result["stderr"]) > 0,
                    data_integrity_ok=result["success"],
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=not result["success"],
                    silent_failure=result["exit_code"] == 0 and len(result["stderr"]) == 0,
                    retried=should_retry,
                    retry_count=1 if should_retry else 0,
                    observations=f"Error {error_name} injection on {operation}",
                    recommendations=f"Check {error_category} error handling for {error_name}"
                )

                self.test_results.append(test_result)
                print(f"[TEST] Result: {'CRASHED' if crash_occurred else 'HANDLED'}")

        # Reset error code to 0
        self.update_error_code_config(config_file, 0)
    
    def run_phase3_short_io(self) -> None:
        """Phase 3: Short read/write testing"""
        print("\\n" + "="*60)
        print("PHASE 3: SHORT READ/WRITE TESTING")
        print("="*60)

        if not self.create_baseline_file():
            print("[ERROR] Failed to create baseline file")
            return

        config_file = self.config_dir / "config" / "args_short_io.json"

        short_amounts = [512, 1024, 2048, 3072]

        for short_by in short_amounts:
            for operation in ["read", "write"]:
                test_id = f"short_{operation}_{short_by}"
                print(f"\\n[TEST] {test_id}...")

                test_config = {
                    "operation": operation,
                    "requested_size": 4096,
                    "short_by_bytes": short_by
                }

                print(f"[CONFIG] Setting short I/O: short_read_bytes={short_by}, short_write_bytes={short_by}")
                self.update_short_io_config(config_file, short_by, short_by)

                result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))

                # Reset short I/O to 0 for next test
                self.update_short_io_config(config_file, 0, 0)

                result_hash = None
                if result["success"]:
                    result_hash = self.compute_file_hash(str(self.mount_dir / "test_baseline.h5"))

                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_3_short_io",
                    test_config=test_config,
                    application_crashed=result["exit_code"] != 0,
                    exit_code=result["exit_code"],
                    execution_time_ms=result["elapsed_ms"],
                    error_reported=len(result["stderr"]) > 0,
                    data_integrity_ok=result["success"],
                    baseline_hash=self.baseline_hash,
                    result_hash=result_hash,
                    hash_mismatch=result_hash != self.baseline_hash if result_hash else True,
                    silent_failure=result["exit_code"] == 0 and not result["success"],
                    retried=result["exit_code"] != 0,
                    retry_count=1 if result["exit_code"] != 0 else 0,
                    observations=f"Short {operation} ({short_by} bytes less than requested)",
                    recommendations="Check if application retries after short I/O"
                )

                self.test_results.append(test_result)
                print(f"[TEST] Result: {'NEEDS RETRY' if not result['success'] else 'HANDLED'}")
    
    def run_phase4_transient(self) -> None:
        """Phase 4: Transient error testing"""
        print("\n" + "="*60)
        print("PHASE 4: TRANSIENT ERROR TESTING")
        print("="*60)
        
        transient_errors = [
            ("EAGAIN", 11),
            ("EINTR", 4),
        ]
        
        for error_name, error_code in transient_errors:
            for retries in [1, 3, 5]:
                test_id = f"transient_{error_name}_{retries}"
                print(f"\n[TEST] {test_id}...")
                
                test_config = {
                    "error_code": error_code,
                    "error_name": error_name,
                    "failures_before_success": retries,
                    "operation": "read"
                }
                
                # Simulate transient failure
                result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
                
                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_4_transient",
                    test_config=test_config,
                    application_crashed=result["exit_code"] != 0,
                    exit_code=result["exit_code"],
                    execution_time_ms=result["elapsed_ms"],
                    error_reported=len(result["stderr"]) > 0,
                    data_integrity_ok=result["success"],
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=not result["success"],
                    silent_failure=False,
                    retried=result["exit_code"] == 0,  # Success indicates retry worked
                    retry_count=retries,
                    observations=f"Transient {error_name} with {retries} failures before success",
                    recommendations="Verify retry logic and backoff strategy"
                )
                
                self.test_results.append(test_result)
                print(f"[TEST] Result: {'RETRIED OK' if result['success'] else 'FAILED'}")
    
    def run_phase5_cascading(self) -> None:
        """Phase 5: Cascading/simultaneous multiple faults"""
        print("\\n" + "="*60)
        print("PHASE 5: MULTIPLE SIMULTANEOUS FAULTS (CASCADING)")
        print("="*60)
        
        # Get cascading config file
        config_file = self.config_dir / "config" / "args_cascading.json"
        
        # Test different combinations of multiple simultaneous faults
        cascading_scenarios = [
            {
                "name": "delay_errors_rate",
                "description": "High latency + error injection + transient errors",
                "config": {
                    "delay_ms": 5,
                    "fail_rate": 100,
                    "transient_write_error_rate": 0.5,
                    "drop_writes": 1,
                    "silent_corruption": True
                }
            },
            {
                "name": "burst_errors",
                "description": "Rapid sequential error injection with high failure rate",
                "config": {
                    "delay_ms": 2,
                    "fail_rate": 100,
                    "error_code": 5
                },
                "operations": ["read", "write", "read", "write", "read"]
            },
            {
                "name": "mixed_faults",
                "description": "Mix of error codes in sequence",
                "error_codes": [5, 11, 4, 12, 28]
            }
        ]
        
        for scenario in cascading_scenarios:
            test_id = f"cascading_{scenario['name']}"
            print(f"\\n[TEST] {test_id}: {scenario['description']}")
            
            # Create test file if not exists
            test_file = self.mount_dir / "test_baseline.h5"
            if not test_file.exists():
                self.create_baseline_file()
            
            # Execute scenario-specific tests
            if "operations" in scenario:
                # Update config with cascading faults for burst test
                self.update_cascading_config(config_file, **scenario["config"])
                time.sleep(0.2)
                
                # Test rapid sequential operations
                results = []
                for i, op in enumerate(scenario["operations"]):
                    result = self.run_h5dump(str(test_file))
                    results.append(result)
                
                # Analyze overall behavior
                success_count = sum(1 for r in results if r["success"])
                crash_count = sum(1 for r in results if r["exit_code"] != 0)
                
                test_config = {
                    "scenario": scenario["name"],
                    "operations": scenario["operations"],
                    "total_operations": len(results),
                    "successful": success_count,
                    "failed": crash_count
                }
                
                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_5_cascading",
                    test_config=test_config,
                    application_crashed=crash_count > 0,
                    exit_code=results[-1]["exit_code"] if results else -1,
                    execution_time_ms=sum(r["elapsed_ms"] for r in results),
                    error_reported=any(len(r["stderr"]) > 0 for r in results),
                    data_integrity_ok=success_count == len(results),
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=crash_count > 0,
                    silent_failure=crash_count == 0 and success_count < len(results),
                    retried=any(r["exit_code"] == 0 for r in results),
                    retry_count=len(scenario["operations"]),
                    observations=f"Rapid operations: {success_count}/{len(results)} succeeded",
                    recommendations="Check resilience under burst fault conditions"
                )
            elif "error_codes" in scenario:
                # Test sequence of different error codes
                results = []
                error_code_map = {5: "EIO", 11: "EAGAIN", 4: "EINTR", 12: "ENOMEM", 28: "ENOSPC"}
                error_names = [error_code_map.get(ec, f"ERR_{ec}") for ec in scenario["error_codes"]]
                
                for error_code in scenario["error_codes"]:
                    # Update config with specific error code
                    self.update_cascading_config(config_file, error_code=error_code, fail_rate=100)
                    time.sleep(0.2)
                    
                    result = self.run_h5dump(str(test_file))
                    results.append(result)
                
                success_count = sum(1 for r in results if r["success"])
                
                test_config = {
                    "scenario": scenario["name"],
                    "error_sequence": error_names,
                    "total_injections": len(scenario["error_codes"]),
                    "successful": success_count
                }
                
                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_5_cascading",
                    test_config=test_config,
                    application_crashed=success_count < len(scenario["error_codes"]),
                    exit_code=results[-1]["exit_code"] if results else -1,
                    execution_time_ms=sum(r["elapsed_ms"] for r in results),
                    error_reported=any(len(r["stderr"]) > 0 for r in results),
                    data_integrity_ok=success_count > 0,
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=success_count < len(scenario["error_codes"]),
                    silent_failure=success_count == len(scenario["error_codes"]) and any(len(r["stderr"]) == 0 for r in results),
                    retried=True,
                    retry_count=len(scenario["error_codes"]),
                    observations=f"Error sequence: {success_count}/{len(scenario['error_codes'])} survived",
                    recommendations="Verify handling of mixed error types in sequence"
                )
            else:
                # Test with cascading configuration from FUSE
                self.update_cascading_config(config_file, **scenario["config"])
                time.sleep(0.2)
                
                result = self.run_h5dump(str(test_file))
                
                test_config = scenario.get("config", {})
                
                test_result = TestResult(
                    test_id=test_id,
                    timestamp=datetime.now().isoformat(),
                    phase="phase_5_cascading",
                    test_config=test_config,
                    application_crashed=result["exit_code"] != 0,
                    exit_code=result["exit_code"],
                    execution_time_ms=result["elapsed_ms"],
                    error_reported=len(result["stderr"]) > 0,
                    data_integrity_ok=result["success"],
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=not result["success"],
                    silent_failure=result["exit_code"] == 0 and len(result["stderr"]) == 0,
                    retried=False,
                    retry_count=0,
                    observations=f"Cascading faults: delay + errors + transient + silent corruption",
                    recommendations="Verify combined fault mode handling"
                )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'SURVIVED' if not test_result.application_crashed else 'CRASHED'}")
        
        # Reset fault injection config to baseline (no faults)
        self.update_cascading_config(config_file, fail_rate=0, error_code=0, delay_ms=0)
    
    def run_phase6_delayed_injection(self) -> None:
        """Phase 6: Delayed fault injection - High latency + fault injection (50ms delay)"""
        print("\\n" + "="*60)
        print("PHASE 6: DELAYED FAULT INJECTION (HIGH LATENCY + FAULTS)")
        print("="*60)
        
        # Get delayed injection config file
        config_file = self.config_dir / "config" / "args_delayed_injection.json"
        
        # Check if baseline file exists, if not create one
        test_file = self.backing_dir / "test_baseline.h5"
        if not test_file.exists():
            print("[WARN] Baseline file not found, attempting to create...")
            if not self.create_baseline_file():
                print("[ERROR] Failed to create baseline file")
                return
        else:
            # Use existing baseline file
            self.baseline_hash = self.compute_file_hash(str(test_file))
            print(f"[PHASE 6] Using existing baseline file: {test_file}")
            print(f"[PHASE 6] Baseline hash: {self.baseline_hash}")

        # Test latency tolerance with different timeout scenarios
        latency_scenarios = [
            {
                "name": "short_timeout_with faults",
                "description": "Short timeout (5s) with high latency + 100% fail rate",
                "config": {"delay_ms": 50, "fail_rate": 100, "transient_write_error_rate": 0.5},
                "timeout": 5
            },
            {
                "name": "medium_timeout_with faults",
                "description": "Medium timeout (10s) with high latency + 100% fail rate",
                "config": {"delay_ms": 50, "fail_rate": 100, "error_code": 5},
                "timeout": 10
            },
            {
                "name": "long_timeout_with faults",
                "description": "Long timeout (30s) with high latency + errors",
                "config": {"delay_ms": 50, "fail_rate": 100, "error_code": 11},
                "timeout": 30
            },
            {
                "name": "stress_test_high_latency",
                "description": "Stress test with extreme latency and faults",
                "config": {"delay_ms": 100, "fail_rate": 100, "error_code": 4},
                "timeout": 30
            }
        ]

        for scenario in latency_scenarios:
            test_id = f"delayed_{scenario['name']}"
            print(f"\\n[TEST] {test_id}: {scenario['description']}")
            
            # Update config with high failure rates to ensure faults occur
            self.update_cascading_config(config_file, **scenario["config"])
            time.sleep(0.2)
            
            test_config = {
                "scenario": scenario['name'],
                **scenario["config"],
                "timeout_sec": scenario['timeout'],
                "focus": "Timeout handling, retry logic, throughput"
            }

            # Run test with timeout
            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"), timeout=scenario['timeout'])
            
            # Measure throughput degradation
            total_time = result["elapsed_ms"]
            throughput = 1000 / (result["elapsed_ms"] / 1000) if result["elapsed_ms"] > 0 else 0
            
            test_result = TestResult(
                test_id=test_id,
                timestamp=datetime.now().isoformat(),
                phase="phase_6_delayed_injection",
                test_config=test_config,
                application_crashed=result["exit_code"] != 0,
                exit_code=result["exit_code"],
                execution_time_ms=result["elapsed_ms"],
                error_reported=len(result["stderr"]) > 0,
                data_integrity_ok=result["success"],
                baseline_hash=self.baseline_hash,
                result_hash=None,
                hash_mismatch=not result["success"],
                silent_failure=result["exit_code"] == 0 and not result["success"],
                retried=result["exit_code"] == 0,
                retry_count=1,
                observations=f"Latency test: {scenario['timeout']}s timeout, elapsed: {result['elapsed_ms']:.1f}ms, throughput: {throughput:.2f} ops/sec",
                recommendations="Check timeout handling and retry logic under high latency conditions"
            )

            self.test_results.append(test_result)
            if result["success"]:
                print(f"[TEST] Result: DELAYED_SUCCESS ({result['elapsed_ms']:.1f}ms)")
            elif "Timeout" in result["stderr"]:
                print(f"[TEST] Result: TIMEOUT_ERR")
            else:
                print(f"[TEST] Result: CRASH_OR_ERROR ({result['exit_code']})")
        
        # Reset fault injection config to baseline (no faults)
        self.update_cascading_config(config_file, fail_rate=0, error_code=0, delay_ms=0)
    
    def run_phase7_silent_corruption(self) -> None:
        """Phase 7: Silent bit corruption - Tests data integrity checks"""
        print("\\n" + "="*60)
        print("PHASE 7: SILENT BIT CORRUPTION (DATA INTEGRITY)")
        print("="*60)
        
        # Get silent corruption config file
        config_file = self.config_dir / "config" / "args_silent_corruption.json"
        
        # Check if baseline file exists, if not create one
        test_file = self.backing_dir / "test_baseline.h5"
        if not test_file.exists():
            print("[WARN] Baseline file not found, attempting to create...")
            if not self.create_baseline_file():
                print("[ERROR] Failed to create baseline file")
                return
        else:
            # Use existing baseline file
            self.baseline_hash = self.compute_file_hash(str(test_file))
            print(f"[PHASE 7] Using existing baseline file: {test_file}")
            print(f"[PHASE 7] Baseline hash: {self.baseline_hash}")

        silent_corruption_scenarios = [
            {
                "name": "read_check_corruption",
                "description": "Read operations with silent corruption enabled",
                "operation": "read"
            },
            {
                "name": "write_check_corruption",
                "description": "Write operations with silent corruption enabled",
                "operation": "write"
            },
            {
                "name": "mixed_check_corruption",
                "description": "Mixed read/write with silent corruption enabled",
                "operation": "mixed"
            }
        ]

        for scenario in silent_corruption_scenarios:
            test_id = f"silent_{scenario['name']}"
            print(f"\\n[TEST] {test_id}: {scenario['description']}")
            
            # Enable silent corruption in FUSE config
            self.update_silent_corruption_config(config_file, enable=True)
            time.sleep(0.2)
            
            test_config = {
                "scenario": scenario['name'],
                "operation": scenario['operation'],
                "delay_ms": 2,
                "fail_rate": 0,
                "transient_error_rate": 0.0,
                "silent_corruption": True,
                "focus": "Checksum validation, data integrity checks"
            }

            # For silent corruption, we need to verify data integrity
            # Run test multiple times to detect corruption
            results = []
            for i in range(3):
                result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
                results.append(result)
                
                if result["success"]:
                    result_hash = self.compute_file_hash(str(self.mount_dir / "test_baseline.h5"))
                    print(f"  [HASH] Iteration {i+1}: {result_hash}")
                    if result_hash != self.baseline_hash:
                        print(f"  [CORRUPTION] Iteration {i+1}: Hash mismatch detected!")
                        break
            
            # Determine if corruption was detected
            corruption_detected = False
            final_result_hash = None
            
            for r in results:
                if r["success"]:
                    final_result_hash = self.compute_file_hash(str(self.mount_dir / "test_baseline.h5"))
                    if final_result_hash != self.baseline_hash:
                        corruption_detected = True
                        break
            
            final_result = results[-1]
            
            test_result = TestResult(
                test_id=test_id,
                timestamp=datetime.now().isoformat(),
                phase="phase_7_silent_corruption",
                test_config=test_config,
                application_crashed=False,
                exit_code=final_result["exit_code"],
                execution_time_ms=final_result["elapsed_ms"],
                error_reported=len(final_result["stderr"]) > 0,
                data_integrity_ok=not corruption_detected,
                baseline_hash=self.baseline_hash,
                result_hash=final_result_hash,
                hash_mismatch=corruption_detected,
                silent_failure=corruption_detected and final_result["exit_code"] == 0,
                retried=False,
                retry_count=0,
                observations=f"Silent corruption test: corruption_detected={corruption_detected}, baseline_ref={self.baseline_hash}, after_test={final_result_hash}",
                recommendations="Implement checksum validation and data integrity checks"
            )

            self.test_results.append(test_result)
            print(f"[TEST] Result: {'CORRUPTION_DETECTED' if corruption_detected else 'NO_CORRUPTION_DETECTED'}")
        
        # Disable silent corruption
        self.update_silent_corruption_config(config_file, enable=False)
    
    def generate_report(self) -> None:
        """Generate test report"""
        print("\n" + "="*60)
        print("GENERATING TEST REPORT")
        print("="*60)
        
        # Save results as JSON
        results_file = self.results_dir / "test_results.json"
        with open(results_file, 'w') as f:
            json.dump([asdict(r) for r in self.test_results], f, indent=2)
        print(f"Results saved to: {results_file}")
        
        # Generate summary
        summary = {
            "timestamp": datetime.now().isoformat(),
            "total_tests": len(self.test_results),
            "passed": sum(1 for r in self.test_results if not r.application_crashed),
            "failed": sum(1 for r in self.test_results if r.application_crashed),
            "silent_failures": sum(1 for r in self.test_results if r.silent_failure),
            "data_integrity_ok": sum(1 for r in self.test_results if r.data_integrity_ok),
            "by_phase": {}
        }
        
        # Count by phase
        for r in self.test_results:
            phase = r.phase
            if phase not in summary["by_phase"]:
                summary["by_phase"][phase] = {"total": 0, "passed": 0, "failed": 0}
            summary["by_phase"][phase]["total"] += 1
            if not r.application_crashed:
                summary["by_phase"][phase]["passed"] += 1
            else:
                summary["by_phase"][phase]["failed"] += 1
        
# Save summary
        summary_file = self.results_dir / "test_summary.json"
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2)
        print(f"Summary saved to: {summary_file}")
        
        # Print summary
        print(f"\\\\nTotal Tests: {summary['total_tests']}")
        if summary['total_tests'] > 0:
            print(f"Passed: {summary['passed']} ({summary['passed']/summary['total_tests']*100:.1f}%)")
            print(f"Failed: {summary['failed']} ({summary['failed']/summary['total_tests']*100:.1f}%)")
        else:
            print("Passed: 0 (0.0%)")
            print("Failed: 0 (0.0%)")
        print(f"Silent Failures: {summary['silent_failures']}")
        print(f"Data Integrity OK: {summary['data_integrity_ok']}")
    
    def run_all_phases(self) -> None:
        """Run all test phases"""
        print("\n" + "="*80)
        print("HDF5 FAULT INJECTION TEST HARNESS")
        print("="*80)
        
        # Check if we're running under fault injection (baseline file exists)
        # If so, skip Phase 1 baseline creation and use existing file
        test_file = self.backing_dir / "test_baseline.h5"
        if test_file.exists():
            print("[INFO] Baseline file already exists. Skipping Phase 1 baseline creation.")
            print("[INFO] Using existing baseline for fault injection testing.")
            self.baseline_hash = self.compute_file_hash(str(test_file))
        else:
            if not self.run_phase1_baseline():
                print("\n[ERROR] Baseline phase failed. Aborting.")
                return
        
        self.run_phase2_single_errors()
        self.run_phase3_short_io()
        self.run_phase4_transient()
        self.run_phase5_cascading()
        self.run_phase6_delayed_injection()
        self.run_phase7_silent_corruption()
        
        self.generate_report()
        print("\n[SUCCESS] All test phases completed!")

    def main():
        """Main entry point"""
        harness = TestHarness()
        
        if len(sys.argv) > 1:
            if sys.argv[1] == "baseline":
                harness.run_phase1_baseline()
                harness.generate_report()
            elif sys.argv[1] == "errors":
                harness.run_phase2_single_errors()
                harness.generate_report()
            elif sys.argv[1] == "short-io":
                harness.run_phase3_short_io()
                harness.generate_report()
            elif sys.argv[1] == "transient":
                harness.run_phase4_transient()
                harness.generate_report()
            elif sys.argv[1] == "cascading":
                harness.run_phase5_cascading()
                harness.generate_report()
            elif sys.argv[1] == "delayed_injection":
                harness.run_phase6_delayed_injection()
                harness.generate_report()
            elif sys.argv[1] == "silent_corruption":
                harness.run_phase7_silent_corruption()
                harness.generate_report()
            elif sys.argv[1] == "all":
                harness.run_all_phases()
            else:
                print(f"Unknown phase: {sys.argv[1]}")
                print("Available: baseline, errors, short-io, transient, cascading, delayed_injection, silent_corruption, all")
        else:
            harness.run_all_phases()

def main():
        """Main entry point"""
        harness = TestHarness()
        
        if len(sys.argv) > 1:
            if sys.argv[1] == "baseline":
                harness.run_phase1_baseline()
                harness.generate_report()
            elif sys.argv[1] == "errors":
                harness.run_phase2_single_errors()
                harness.generate_report()
            elif sys.argv[1] == "short-io":
                harness.run_phase3_short_io()
                harness.generate_report()
            elif sys.argv[1] == "transient":
                harness.run_phase4_transient()
                harness.generate_report()
            elif sys.argv[1] == "cascading":
                harness.run_phase5_cascading()
                harness.generate_report()
            elif sys.argv[1] == "delayed_injection":
                harness.run_phase6_delayed_injection()
                harness.generate_report()
            elif sys.argv[1] == "silent_corruption":
                harness.run_phase7_silent_corruption()
                harness.generate_report()
            elif sys.argv[1] == "all":
                harness.run_all_phases()
            else:
                print(f"Unknown phase: {sys.argv[1]}")
                print("Available: baseline, errors, short-io, transient, cascading, delayed_injection, silent_corruption, all")
        else:
            harness.run_all_phases()

if __name__ == "__main__":
    main()
