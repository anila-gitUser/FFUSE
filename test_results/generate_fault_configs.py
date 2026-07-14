from config.paths import get_test_results_dir, get_merged_results_path
#!/usr/bin/env python3
"""
Enhanced Fault Injector Configuration Generator

Generates configuration files for fault injection testing with support for:
- POSIX error codes (from man 2 read/write)
- Short read/write operations  
- Transient error scenarios
- Cascading faults
"""

import json
import sys
from enum import Enum
from pathlib import Path

class ErrorCode(Enum):
    """POSIX error codes from man 2 read/write"""
    EAGAIN = (11, "Resource temporarily unavailable", "transient")
    EBADF = (9, "Bad file descriptor", "fatal")
    EFAULT = (14, "Bad address", "fatal")
    EINTR = (4, "Interrupted system call", "transient")
    EINVAL = (22, "Invalid argument", "fatal")
    EIO = (5, "Input/output error", "fatal")
    EISDIR = (21, "Is a directory", "fatal")
    ENOMEM = (12, "Out of memory", "fatal")
    ENOSPC = (28, "No space left on device", "fatal")
    EPERM = (1, "Operation not permitted", "fatal")
    EBUSY = (16, "Device or resource busy", "transient")
    EACCES = (13, "Permission denied", "fatal")

class FaultModel(Enum):
    """Types of fault models"""
    SINGLE = "single"              # Single fault occurrence
    REPEATED = "repeated"          # Repeated at intervals
    RANDOM = "random"              # Random locations
    TRANSIENT = "transient"        # Temporary failure then success
    CASCADING = "cascading"        # Multiple correlated faults
    SHORT_READ = "short_read"      # Return fewer bytes than requested
    SHORT_WRITE = "short_write"    # Report fewer bytes written
    SILENT_CORRUPTION = "silent_corruption"  # Data modified silently

class FaultInjectorConfigGenerator:
    """Generate fault injection configurations"""
    
    def __init__(self, output_dir=None):
        if output_dir is None:
            output_dir = str(Path(__file__).resolve().parent.parent / "test_results_data" / "configs")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_single_error_config(self, error_code: ErrorCode, 
                                     operation: str = "read", 
                                     offset: int = 8192,
                                     file_pattern: str = "*.h5") -> dict:
        """Generate config for single error injection"""
        return {
            "test_id": f"error_{error_code.name}_single_{operation}",
            "model": FaultModel.SINGLE.value,
            "error_code": error_code.value[0],
            "error_name": error_code.name,
            "error_description": error_code.value[1],
            "error_category": error_code.value[2],
            "operation": operation,  # "read" or "write"
            "injection_count": 1,
            "injection_offset": offset,
            "file_pattern": file_pattern
        }
    
    def generate_short_io_config(self, operation: str = "read", 
                                 original_size: int = 4096,
                                 short_by: int = 1024) -> dict:
        """Generate config for short read/write"""
        actual_size = original_size - short_by
        return {
            "test_id": f"short_{operation}_{short_by}",
            "model": FaultModel.SHORT_READ.value if operation == "read" else FaultModel.SHORT_WRITE.value,
            "operation": operation,
            "requested_size": original_size,
            "actual_returned_size": actual_size,
            "short_by_bytes": short_by,
            "details": f"Request {original_size} bytes, return only {actual_size}"
        }
    
    def generate_transient_config(self, error_code: ErrorCode,
                                  operation: str = "read",
                                  failures_before_success: int = 3) -> dict:
        """Generate config for transient error (fail N times, then succeed)"""
        return {
            "test_id": f"transient_{error_code.name}_{operation}_{failures_before_success}",
            "model": FaultModel.TRANSIENT.value,
            "error_code": error_code.value[0],
            "error_name": error_code.name,
            "operation": operation,
            "failures_before_success": failures_before_success,
            "description": f"Fail with {error_code.name} {failures_before_success} times, then succeed",
            "expectation": "Application should retry and eventually succeed"
        }
    
    def generate_cascading_config(self, error_codes: list,
                                  fault_frequency: float = 0.1) -> dict:
        """Generate config for cascading faults"""
        error_info = []
        for ec in error_codes:
            if isinstance(ec, str):
                ec = ErrorCode[ec]
            error_info.append({
                "code": ec.value[0],
                "name": ec.name,
                "category": ec.value[2]
            })
        
        return {
            "test_id": f"cascading_{'_'.join([e['name'] for e in error_info])}",
            "model": FaultModel.CASCADING.value,
            "error_sequence": error_info,
            "fault_frequency": fault_frequency,
            "description": "Multiple errors in rapid sequence",
            "expectation": "Application should handle error escalation gracefully"
        }
    
    def generate_repeated_config(self, error_code: ErrorCode,
                                 operation: str = "read",
                                 interval: int = 100,  # bytes
                                 count: int = 5) -> dict:
        """Generate config for repeated errors at intervals"""
        return {
            "test_id": f"repeated_{error_code.name}_{operation}_{count}x",
            "model": FaultModel.REPEATED.value,
            "error_code": error_code.value[0],
            "error_name": error_code.name,
            "operation": operation,
            "injection_interval": interval,
            "injection_count": count,
            "description": f"Inject {error_code.name} every {interval} bytes, {count} times"
        }
    
    def generate_silent_corruption_config(self, offset: int = 8192,
                                          corruption_pattern: str = "bitflip") -> dict:
        """Generate config for silent data corruption"""
        return {
            "test_id": f"silent_corruption_{corruption_pattern}_{offset}",
            "model": FaultModel.SILENT_CORRUPTION.value,
            "offset": offset,
            "corruption_pattern": corruption_pattern,
            "patterns": {
                "bitflip": "Single bit flip in data",
                "byteflip": "Flip one byte",
                "pattern": "Replace with known bad pattern (0xDEADBEEF)",
                "random": "Replace with random bytes"
            },
            "description": f"Corrupt data at {offset} with {corruption_pattern}",
            "expectation": "Check if corruption is detected by HDF5 integrity checks"
        }
    
    def generate_comprehensive_test_suite(self) -> dict:
        """Generate complete test suite configuration"""
        suite = {
            "test_suite_name": "HDF5 Fault Injection Comprehensive Testing",
            "version": "1.0",
            "phases": {
                "phase_1_baseline": {
                    "name": "Baseline Testing (No Faults)",
                    "tests": [
                        {
                            "test_id": "baseline_read",
                            "description": "Read HDF5 file without faults",
                            "command": f"h5dump -A {Path.home()/ 'fuse_test' / 'mount' / 'test.h5'}"
                        },
                        {
                            "test_id": "baseline_write",  
                            "description": "Write HDF5 file without faults",
                            "command": "python3 test_write.py"
                        }
                    ]
                },
                "phase_2_single_errors": {
                    "name": "Single Error Code Injection",
                    "tests": []
                },
                "phase_3_short_io": {
                    "name": "Short Read/Write Testing",
                    "tests": []
                },
                "phase_4_transient": {
                    "name": "Transient Error Testing",
                    "tests": []
                },
                "phase_5_cascading": {
                    "name": "Cascading and Repeated Faults",
                    "tests": []
                }
            }
        }
        
        # Phase 2: Single errors for each error code
        for error_code in ErrorCode:
            for operation in ["read", "write"]:
                config = self.generate_single_error_config(error_code, operation)
                suite["phases"]["phase_2_single_errors"]["tests"].append(config)
        
        # Phase 3: Short I/O tests
        for short_amount in [512, 1024, 2048, 3072]:
            suite["phases"]["phase_3_short_io"]["tests"].append(
                self.generate_short_io_config("read", 4096, short_amount)
            )
            suite["phases"]["phase_3_short_io"]["tests"].append(
                self.generate_short_io_config("write", 4096, short_amount)
            )
        
        # Phase 4: Transient errors
        transient_errors = [ErrorCode.EAGAIN, ErrorCode.EINTR, ErrorCode.EBUSY]
        for error in transient_errors:
            for retries in [1, 3, 5]:
                suite["phases"]["phase_4_transient"]["tests"].append(
                    self.generate_transient_config(error, "read", retries)
                )
        
        # Phase 5: Cascading
        suite["phases"]["phase_5_cascading"]["tests"].append(
            self.generate_cascading_config(["EIO", "EAGAIN", "ENOMEM"])
        )
        suite["phases"]["phase_5_cascading"]["tests"].append(
            self.generate_repeated_config(ErrorCode.EIO, "read", 512, 5)
        )
        
        return suite
    
    def save_config(self, config: dict, filename: str) -> Path:
        """Save configuration to JSON file"""
        output_file = self.output_dir / filename
        with open(output_file, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Saved config to {output_file}")
        return output_file
    
    def generate_all_configs(self) -> None:
        """Generate all test configurations"""
        print("Generating comprehensive test suite...")
        
        # Generate main test suite
        suite = self.generate_comprehensive_test_suite()
        self.save_config(suite, "test_suite_comprehensive.json")
        
        # Generate individual error code configs
        for error_code in ErrorCode:
            for operation in ["read", "write"]:
                config = self.generate_single_error_config(error_code, operation)
                filename = f"error_{error_code.name.lower()}_{operation}.json"
                self.save_config(config, filename)
        
        # Generate short I/O configs
        for short_amount in [512, 1024, 2048, 3072]:
            for op in ["read", "write"]:
                config = self.generate_short_io_config(op, 4096, short_amount)
                filename = f"short_{op}_{short_amount}.json"
                self.save_config(config, filename)
        
        # Generate transient configs
        for error in [ErrorCode.EAGAIN, ErrorCode.EINTR]:
            for retries in [1, 3, 5]:
                config = self.generate_transient_config(error, "read", retries)
                filename = f"transient_{error.name.lower()}_{retries}.json"
                self.save_config(config, filename)
        
        # Generate cascading configs
        for corruption_type in ["bitflip", "byteflip", "pattern"]:
            config = self.generate_silent_corruption_config(corruption_pattern=corruption_type)
            filename = f"corruption_{corruption_type}.json"
            self.save_config(config, filename)
        
        print("\nAll configurations generated successfully!")
        print(f"Configuration files saved to: {self.output_dir}")


if __name__ == "__main__":
    generator = FaultInjectorConfigGenerator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "list":
            print("\nAvailable Error Codes:")
            for error in ErrorCode:
                print(f"  {error.name:10} ({error.value[0]:2}) - {error.value[1]}")
            print("\nAvailable Fault Models:")
            for model in FaultModel:
                print(f"  {model.value}")
        else:
            print("Usage: python3 generate_fault_configs.py [list|generate]")
            sys.exit(1)
    else:
        generator.generate_all_configs()
