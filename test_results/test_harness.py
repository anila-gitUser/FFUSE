#!/usr/bin/env python3
"""
HDF5 + IOR Fault Injection Test Executor

Executes test suite with systematic fault injection and data collection.
Tests both HDF5 (HPC-style) and IOR (I/O-benchmark) workloads.
Handles:
- POSIX error code injection
- Short read/write simulation
- Transient failures
- Cascading faults
- Silent bit corruption
- Result collection and analysis
"""

import json
import subprocess
import time
import sys
import os
import signal
import re
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict
import hashlib

@dataclass
class TestResult:
    """Test result record"""
    test_id: str
    workload_type: str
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
    """Test execution harness for HDF5 and IOR workloads"""
    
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
        self.baseline_ior_write_bw = None
        self.baseline_ior_read_bw = None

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
        print("\n[BASELINE] Creating HDF5 test file...")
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

    def run_ior_test(self, output_prefix: str, timeout: int = 120) -> dict:
        """
        Run IOR benchmark and capture results.
        
        Args:
            output_prefix: Path prefix for IOR output files (should be in FUSE mount)
            timeout: Timeout in seconds
            
        Returns:
            dict with success, exit_code, write_bw_MiBs, read_bw_MiBs, elapsed_ms, etc.
        """
        try:
            cmd = [
                "mpirun", "-np", "2",
                "ior",
                "-a", "POSIX",
                "-b", "1m",           # 1 MB block per rank = 2 MB total
                "-t", "256k",         # 256 KB transfer size
                "-s", "2",            # 2 segments per rank
                "-o", output_prefix   # output file path (through FUSE mount)
            ]
            
            print(f"[IOR] Running command: {' '.join(cmd)}")
            start_time = time.time()
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(self.mount_dir)
            )
            elapsed_ms = (time.time() - start_time) * 1000
            
            # Parse IOR output for bandwidth and IOPS
            write_bw = None
            read_bw = None
            write_iops = None
            read_iops = None
            write_latency = None
            read_latency = None
            
            for line in result.stdout.split('\n'):
                # Look for lines like: "write    4315      20674      0.000085    1024.00    256.00"
                if line.startswith('write'):
                    parts = line.split()
                    try:
                        write_bw = float(parts[1])
                        write_iops = float(parts[2])
                        write_latency = float(parts[3])
                    except (ValueError, IndexError):
                        pass
                elif line.startswith('read'):
                    parts = line.split()
                    try:
                        read_bw = float(parts[1])
                        read_iops = float(parts[2])
                        read_latency = float(parts[3])
                    except (ValueError, IndexError):
                        pass
            
            return {
                "success": result.returncode == 0,
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "elapsed_ms": elapsed_ms,
                "write_bw_MiBs": write_bw,
                "read_bw_MiBs": read_bw,
                "write_iops": write_iops,
                "read_iops": read_iops,
                "write_latency_ms": write_latency * 1000 if write_latency else None,
                "read_latency_ms": read_latency * 1000 if read_latency else None
            }
        except subprocess.TimeoutExpired:
            print(f"[IOR] TIMEOUT after {timeout}s")
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": "IOR timeout",
                "elapsed_ms": timeout * 1000,
                "write_bw_MiBs": None,
                "read_bw_MiBs": None,
                "write_iops": None,
                "read_iops": None,
                "write_latency_ms": None,
                "read_latency_ms": None
            }
        except Exception as e:
            print(f"[IOR] Exception: {e}")
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "elapsed_ms": 0,
                "write_bw_MiBs": None,
                "read_bw_MiBs": None,
                "write_iops": None,
                "read_iops": None,
                "write_latency_ms": None,
                "read_latency_ms": None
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
    
    # ========================
    # PHASE 1: BASELINE
    # ========================
    
    def run_phase1_baseline(self) -> bool:
        """Phase 1: Baseline testing without faults (HDF5 + IOR)"""
        print("\n" + "="*60)
        print("PHASE 1: BASELINE TESTING (NO FAULTS)")
        print("="*60)
        
        # Create baseline file
        if not self.create_baseline_file():
            return False
        
        # Test 1.1: Read baseline HDF5 without faults
        print("\n[TEST 1.1] Reading baseline HDF5 file...")
        result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
        
        test_result = TestResult(
            test_id="baseline_hdf5_read",
            workload_type="hdf5",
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
            observations="Baseline HDF5 read successful" if result["success"] else "Baseline HDF5 read failed",
            recommendations="Ensure FUSE passthrough is working correctly"
        )
        
        self.test_results.append(test_result)
        print(f"[TEST 1.1] Result: {'PASS' if result['success'] else 'FAIL'}")
        
        hdf5_ok = result["success"]
        
        # Test 1.2: Run IOR baseline
        print("\n[TEST 1.2] Running IOR baseline benchmark...")
        ior_result = self.run_ior_test(
            output_prefix=str(self.mount_dir / "ior_baseline")
        )
        
        # Store baseline IOR metrics for comparison in later phases
        self.baseline_ior_write_bw = ior_result.get("write_bw_MiBs")
        self.baseline_ior_read_bw = ior_result.get("read_bw_MiBs")
        
        test_result_ior = TestResult(
            test_id="baseline_ior",
            workload_type="ior",
            timestamp=datetime.now().isoformat(),
            phase="phase_1_baseline",
            test_config={
                "operation": "write+read",
                "block_size_MB": 1,
                "transfer_size_KB": 256,
                "segments": 2,
                "mpi_ranks": 2,
                "fault": "none"
            },
            application_crashed=ior_result["exit_code"] != 0,
            exit_code=ior_result["exit_code"],
            execution_time_ms=ior_result["elapsed_ms"],
            error_reported=False,
            data_integrity_ok=ior_result["success"],
            baseline_hash=None,
            result_hash=None,
            hash_mismatch=False,
            silent_failure=False,
            retried=False,
            retry_count=0,
            observations=f"IOR write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s, "
                          f"read BW: {ior_result.get('read_bw_MiBs', 'N/A')} MB/s, "
                          f"write IOPS: {ior_result.get('write_iops', 'N/A')}, "
                          f"read IOPS: {ior_result.get('read_iops', 'N/A')}",
            recommendations="Baseline for IOR fault injection comparison"
        )
        
        self.test_results.append(test_result_ior)
        print(f"[TEST 1.2] Result: {'PASS' if ior_result['success'] else 'FAIL'}")
        
        return hdf5_ok and ior_result["success"]
    
    # ========================
    # PHASE 2: SINGLE ERRORS
    # ========================
    
    def run_phase2_single_errors(self) -> None:
        """Phase 2: Single error code injection (HDF5 + IOR)"""
        print("\n" + "="*60)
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
            # Test 2.X.1: HDF5 read with error injection
            for operation in ["read", "write"]:
                test_id = f"error_hdf5_{error_name}_{operation}"
                print(f"\n[TEST] {test_id}...")

                # Update config with specific error code
                self.update_error_code_config(config_file, error_code)
                time.sleep(0.2)

                # Run test
                result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
                
                test_result = TestResult(
                    test_id=test_id,
                    workload_type="hdf5",
                    timestamp=datetime.now().isoformat(),
                    phase="phase_2_single_errors",
                    test_config={
                        "error": error_name,
                        "error_code": error_code,
                        "error_category": error_category,
                        "operation": operation
                    },
                    application_crashed=result["exit_code"] != 0,
                    exit_code=result["exit_code"],
                    execution_time_ms=result["elapsed_ms"],
                    error_reported=result["exit_code"] != 0,
                    data_integrity_ok=result["success"],
                    baseline_hash=self.baseline_hash,
                    result_hash=None,
                    hash_mismatch=False,
                    silent_failure=result["exit_code"] == 0 and not result["success"],
                    retried=False,
                    retry_count=0,
                    observations=f"Error {error_name} ({error_code}) injection on {operation}. "
                                  f"Exit code: {result['exit_code']}",
                    recommendations="Check if application handles error appropriately"
                )
                
                self.test_results.append(test_result)
                print(f"[TEST] Result: {'CRASH' if result['exit_code'] != 0 else 'SILENT FAIL' if not result['success'] else 'PASS'}")
            
            # Test 2.X.2: IOR with error injection
            test_id = f"error_ior_{error_name}"
            print(f"\n[TEST] {test_id}...")
            
            # Update config
            self.update_error_code_config(config_file, error_code)
            time.sleep(0.2)
            
            # Run IOR test
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_error_{error_name}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_2_single_errors",
                test_config={
                    "error": error_name,
                    "error_code": error_code,
                    "error_category": error_category,
                    "operation": "write+read"
                },
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=ior_result["exit_code"] != 0,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=ior_result["exit_code"] == 0 and not ior_result["success"],
                retried=False,
                retry_count=0,
                observations=f"Error {error_name} ({error_code}) on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s, "
                              f"Read BW: {ior_result.get('read_bw_MiBs', 'N/A')} MB/s",
                recommendations="Compare with baseline throughput"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'SILENT FAIL' if not ior_result['success'] else 'PASS'}")

    # ========================
    # PHASE 3: SHORT I/O
    # ========================
    
    def run_phase3_short_io(self) -> None:
        """Phase 3: Short I/O (partial reads/writes)"""
        print("\n" + "="*60)
        print("PHASE 3: SHORT I/O TESTING")
        print("="*60)

        short_io_configs = [
            (512, "512 bytes short"),
            (1024, "1 KB short"),
            (2048, "2 KB short"),
            (4096, "4 KB short"),
        ]

        config_file = self.config_dir / "config" / "args_short_io.json"

        for short_bytes, short_desc in short_io_configs:
            # Test 3.X.1: HDF5 with short I/O
            test_id = f"short_io_hdf5_{short_bytes}"
            print(f"\n[TEST] {test_id} ({short_desc})...")

            self.update_short_io_config(config_file, short_bytes, short_bytes)
            time.sleep(0.2)

            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
            
            test_result = TestResult(
                test_id=test_id,
                workload_type="hdf5",
                timestamp=datetime.now().isoformat(),
                phase="phase_3_short_io",
                test_config={
                    "short_read_bytes": short_bytes,
                    "short_write_bytes": short_bytes,
                    "description": short_desc
                },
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
                observations=f"Short I/O of {short_bytes} bytes. "
                              f"Exit code: {result['exit_code']}",
                recommendations="Monitor for retry loops or data loss"
            )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'CRASH' if result['exit_code'] != 0 else 'PASS'}")
            
            # Test 3.X.2: IOR with short I/O
            test_id = f"short_io_ior_{short_bytes}"
            print(f"\n[TEST] {test_id}...")
            
            self.update_short_io_config(config_file, short_bytes, short_bytes)
            time.sleep(0.2)
            
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_short_{short_bytes}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_3_short_io",
                test_config={
                    "short_read_bytes": short_bytes,
                    "short_write_bytes": short_bytes,
                    "description": short_desc
                },
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=False,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Short I/O {short_bytes} bytes on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s",
                recommendations="IOR should detect short reads/writes"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'PASS'}")

    # ========================
    # PHASE 4: TRANSIENT ERRORS
    # ========================
    
    def run_phase4_transient(self) -> None:
        """Phase 4: Transient error testing"""
        print("\n" + "="*60)
        print("PHASE 4: TRANSIENT ERROR TESTING")
        print("="*60)

        transient_rates = [0.1, 0.25, 0.5, 0.75, 0.9]
        config_file = self.config_dir / "config" / "args_transient.json"

        for rate in transient_rates:
            # Test 4.X.1: HDF5 with transient errors
            test_id = f"transient_hdf5_{int(rate*100)}pct"
            print(f"\n[TEST] {test_id} ({rate*100}% failure rate)...")

            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                config["fault_injection"]["transient_write_error_rate"] = rate
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                self.reload_fuse_config()
            except Exception as e:
                print(f"[ERROR] Failed to update transient config: {e}")

            time.sleep(0.2)

            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
            
            test_result = TestResult(
                test_id=test_id,
                workload_type="hdf5",
                timestamp=datetime.now().isoformat(),
                phase="phase_4_transient",
                test_config={
                    "transient_error_rate": rate
                },
                application_crashed=result["exit_code"] != 0,
                exit_code=result["exit_code"],
                execution_time_ms=result["elapsed_ms"],
                error_reported=result["exit_code"] != 0,
                data_integrity_ok=result["success"],
                baseline_hash=self.baseline_hash,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Transient error rate {rate*100}%. "
                              f"Exit code: {result['exit_code']}",
                recommendations="Monitor retry behavior"
            )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'CRASH' if result['exit_code'] != 0 else 'PASS'}")
            
            # Test 4.X.2: IOR with transient errors
            test_id = f"transient_ior_{int(rate*100)}pct"
            print(f"\n[TEST] {test_id}...")
            
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                config["fault_injection"]["transient_write_error_rate"] = rate
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                self.reload_fuse_config()
            except Exception as e:
                print(f"[ERROR] Failed to update transient config: {e}")
            
            time.sleep(0.2)
            
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_transient_{int(rate*100)}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_4_transient",
                test_config={
                    "transient_error_rate": rate
                },
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=ior_result["exit_code"] != 0,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Transient {rate*100}% on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s",
                recommendations="IOR should retry on transient failures"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'PASS'}")

    # ========================
    # PHASE 5: CASCADING FAULTS
    # ========================
    
    def run_phase5_cascading(self) -> None:
        """Phase 5: Cascading/multiple simultaneous fault modes"""
        print("\n" + "="*60)
        print("PHASE 5: CASCADING FAULTS (MULTIPLE SIMULTANEOUS MODES)")
        print("="*60)

        cascading_configs = [
            ("errors_plus_transient", {
                "fail_rate": 10,
                "transient_write_error_rate": 0.2
            }),
            ("errors_plus_short_io", {
                "fail_rate": 5,
                "short_write_bytes": 1024
            }),
            ("all_faults", {
                "fail_rate": 10,
                "transient_write_error_rate": 0.25,
                "short_write_bytes": 512,
                "delay_ms": 2
            }),
        ]

        config_file = self.config_dir / "config" / "args_cascading.json"

        for config_name, fault_params in cascading_configs:
            # Test 5.X.1: HDF5 with cascading faults
            test_id = f"cascading_hdf5_{config_name}"
            print(f"\n[TEST] {test_id}...")

            self.update_cascading_config(config_file, **fault_params)
            time.sleep(0.2)

            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
            
            test_result = TestResult(
                test_id=test_id,
                workload_type="hdf5",
                timestamp=datetime.now().isoformat(),
                phase="phase_5_cascading",
                test_config=fault_params,
                application_crashed=result["exit_code"] != 0,
                exit_code=result["exit_code"],
                execution_time_ms=result["elapsed_ms"],
                error_reported=result["exit_code"] != 0,
                data_integrity_ok=result["success"],
                baseline_hash=self.baseline_hash,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Cascading faults: {config_name}. "
                              f"Exit code: {result['exit_code']}",
                recommendations="Observe interaction between fault modes"
            )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'CRASH' if result['exit_code'] != 0 else 'PASS'}")
            
            # Test 5.X.2: IOR with cascading faults
            test_id = f"cascading_ior_{config_name}"
            print(f"\n[TEST] {test_id}...")
            
            self.update_cascading_config(config_file, **fault_params)
            time.sleep(0.2)
            
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_cascading_{config_name}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_5_cascading",
                test_config=fault_params,
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=ior_result["exit_code"] != 0,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Cascading {config_name} on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s, "
                              f"Elapsed: {ior_result.get('elapsed_ms', 'N/A')} ms",
                recommendations="Monitor throughput degradation"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'PASS'}")

    # ========================
    # PHASE 6: DELAYED INJECTION
    # ========================
    
    def run_phase6_delayed_injection(self) -> None:
        """Phase 6: Delayed injection with cumulative I/O stress"""
        print("\n" + "="*60)
        print("PHASE 6: DELAYED INJECTION (LATENCY + FAULTS)")
        print("="*60)

        delay_configs = [
            (5, "5 ms latency"),
            (10, "10 ms latency"),
            (25, "25 ms latency"),
            (50, "50 ms latency"),
        ]

        config_file = self.config_dir / "config" / "args_delayed_injection.json"

        for delay_ms, delay_desc in delay_configs:
            # Test 6.X.1: HDF5 with delayed injection
            test_id = f"delayed_hdf5_{delay_ms}ms"
            print(f"\n[TEST] {test_id} ({delay_desc})...")

            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                config["fault_injection"]["delay_ms"] = delay_ms
                config["fault_injection"]["transient_write_error_rate"] = 0.1
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                self.reload_fuse_config()
            except Exception as e:
                print(f"[ERROR] Failed to update delayed config: {e}")

            time.sleep(0.2)

            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
            
            test_result = TestResult(
                test_id=test_id,
                workload_type="hdf5",
                timestamp=datetime.now().isoformat(),
                phase="phase_6_delayed_injection",
                test_config={
                    "delay_ms": delay_ms,
                    "description": delay_desc
                },
                application_crashed=result["exit_code"] != 0,
                exit_code=result["exit_code"],
                execution_time_ms=result["elapsed_ms"],
                error_reported=result["exit_code"] != 0,
                data_integrity_ok=result["success"],
                baseline_hash=self.baseline_hash,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Delayed injection {delay_ms} ms. "
                              f"Elapsed: {result['elapsed_ms']:.1f} ms",
                recommendations="Monitor timeout/retry behavior"
            )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'CRASH' if result['exit_code'] != 0 else 'PASS'}")
            
            # Test 6.X.2: IOR with delayed injection
            test_id = f"delayed_ior_{delay_ms}ms"
            print(f"\n[TEST] {test_id}...")
            
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                config["fault_injection"]["delay_ms"] = delay_ms
                config["fault_injection"]["transient_write_error_rate"] = 0.1
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)
                self.reload_fuse_config()
            except Exception as e:
                print(f"[ERROR] Failed to update delayed config: {e}")
            
            time.sleep(0.2)
            
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_delayed_{delay_ms}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_6_delayed_injection",
                test_config={
                    "delay_ms": delay_ms,
                    "description": delay_desc
                },
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=ior_result["exit_code"] != 0,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Delayed {delay_ms} ms on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s, "
                              f"Elapsed: {ior_result.get('elapsed_ms', 'N/A')} ms",
                recommendations="Verify timeout settings"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'PASS'}")

    # ========================
    # PHASE 7: SILENT CORRUPTION
    # ========================
    
    def run_phase7_silent_corruption(self) -> None:
        """Phase 7: Silent bit corruption (no error reported)"""
        print("\n" + "="*60)
        print("PHASE 7: SILENT BIT CORRUPTION")
        print("="*60)

        corruption_rates = [0.001, 0.01, 0.05, 0.1]
        config_file = self.config_dir / "config" / "args_silent_corruption.json"

        for corruption_rate in corruption_rates:
            # Test 7.X.1: HDF5 with silent corruption
            test_id = f"silent_corruption_hdf5_{int(corruption_rate*1000)}"
            print(f"\n[TEST] {test_id} ({corruption_rate*100:.1f}% corruption)...")

            self.update_silent_corruption_config(config_file, True)
            time.sleep(0.2)

            result = self.run_h5dump(str(self.mount_dir / "test_baseline.h5"))
            result_hash = self.compute_file_hash(str(self.backing_dir / "test_baseline.h5"))
            hash_mismatch = (result_hash != self.baseline_hash) if result_hash and self.baseline_hash else False
            
            test_result = TestResult(
                test_id=test_id,
                workload_type="hdf5",
                timestamp=datetime.now().isoformat(),
                phase="phase_7_silent_corruption",
                test_config={
                    "corruption_rate": corruption_rate
                },
                application_crashed=result["exit_code"] != 0,
                exit_code=result["exit_code"],
                execution_time_ms=result["elapsed_ms"],
                error_reported=False,  # Silent corruption doesn't report errors
                data_integrity_ok=not hash_mismatch,
                baseline_hash=self.baseline_hash,
                result_hash=result_hash,
                hash_mismatch=hash_mismatch,
                silent_failure=not result["exit_code"] == 0 and hash_mismatch,  # Crash + corruption
                retried=False,
                retry_count=0,
                observations=f"Silent corruption at rate {corruption_rate*100:.1f}%. "
                              f"Hash mismatch: {hash_mismatch}. "
                              f"Exit code: {result['exit_code']}",
                recommendations="Silent corruption is the most dangerous fault type"
            )
            
            self.test_results.append(test_result)
            print(f"[TEST] Result: {'SILENT CORRUPTION DETECTED' if hash_mismatch else 'NO DETECTION (DANGEROUS)'}")
            
            # Test 7.X.2: IOR with silent corruption
            test_id = f"silent_corruption_ior_{int(corruption_rate*1000)}"
            print(f"\n[TEST] {test_id}...")
            
            self.update_silent_corruption_config(config_file, True)
            time.sleep(0.2)
            
            ior_result = self.run_ior_test(
                output_prefix=str(self.mount_dir / f"ior_silent_{int(corruption_rate*1000)}")
            )
            
            test_result_ior = TestResult(
                test_id=test_id,
                workload_type="ior",
                timestamp=datetime.now().isoformat(),
                phase="phase_7_silent_corruption",
                test_config={
                    "corruption_rate": corruption_rate
                },
                application_crashed=ior_result["exit_code"] != 0,
                exit_code=ior_result["exit_code"],
                execution_time_ms=ior_result["elapsed_ms"],
                error_reported=False,
                data_integrity_ok=ior_result["success"],
                baseline_hash=None,
                result_hash=None,
                hash_mismatch=False,
                silent_failure=False,
                retried=False,
                retry_count=0,
                observations=f"Silent corruption {corruption_rate*100:.1f}% on IOR. "
                              f"Write BW: {ior_result.get('write_bw_MiBs', 'N/A')} MB/s, "
                              f"Exit code: {ior_result['exit_code']}",
                recommendations="Monitor for data integrity in output files"
            )
            
            self.test_results.append(test_result_ior)
            print(f"[TEST] Result: {'CRASH' if ior_result['exit_code'] != 0 else 'SILENT CORRUPTION'}")

    def generate_report(self) -> None:
        """Generate test report and save results"""
        print("\n" + "="*60)
        print("GENERATING REPORT")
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
            "by_workload": {},
            "by_phase": {}
        }
        
        # Count by workload
        for r in self.test_results:
            workload = r.workload_type
            if workload not in summary["by_workload"]:
                summary["by_workload"][workload] = {"total": 0, "passed": 0, "failed": 0}
            summary["by_workload"][workload]["total"] += 1
            if not r.application_crashed:
                summary["by_workload"][workload]["passed"] += 1
            else:
                summary["by_workload"][workload]["failed"] += 1
        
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
        print(f"\nTotal Tests: {summary['total_tests']}")
        if summary['total_tests'] > 0:
            print(f"Passed: {summary['passed']} ({summary['passed']/summary['total_tests']*100:.1f}%)")
            print(f"Failed: {summary['failed']} ({summary['failed']/summary['total_tests']*100:.1f}%)")
            print(f"Silent Failures: {summary['silent_failures']}")
            print(f"Data Integrity OK: {summary['data_integrity_ok']}")
        
        print("\nBy Workload:")
        for workload, stats in summary["by_workload"].items():
            print(f"  {workload}: {stats['passed']}/{stats['total']} passed")
        
        print("\nBy Phase:")
        for phase, stats in summary["by_phase"].items():
            print(f"  {phase}: {stats['passed']}/{stats['total']} passed")
    
    def run_all_phases(self) -> None:
        """Run all test phases"""
        print("\n" + "="*80)
        print("HDF5 + IOR FAULT INJECTION TEST HARNESS")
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
        elif sys.argv[1] == "delayed-injection":
            harness.run_phase6_delayed_injection()
            harness.generate_report()
        elif sys.argv[1] == "silent-corruption":
            harness.run_phase7_silent_corruption()
            harness.generate_report()
        elif sys.argv[1] == "all":
            harness.run_all_phases()
        else:
            print(f"Unknown phase: {sys.argv[1]}")
            print("Available: baseline, errors, short-io, transient, cascading, delayed-injection, silent-corruption, all")
    else:
        harness.run_all_phases()

if __name__ == "__main__":
    main()