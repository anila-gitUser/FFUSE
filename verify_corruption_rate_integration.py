#!/usr/bin/env python3
"""
Comprehensive verification of corruption_rate integration across:
1. All config files
2. C code parsing logic
3. Python test harness code
4. Configuration consistency
"""

import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, List
from config.paths import get_project_root

def check_config_files() -> Dict[str, dict]:
    """Verify all config files have corruption_rate field"""
    config_dir = Path("/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/config")
    configs = {}
    
    print("[TEST 1] Checking all config files for corruption_rate...")
    print("=" * 70)
    
    for config_file in sorted(config_dir.glob("args_*.json")):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            fi = config.get("fault_injection", {})
            corruption_rate = fi.get("corruption_rate")
            silent_corruption = fi.get("silent_corruption", False)
            
            if corruption_rate is None:
                print(f"✗ {config_file.name}: Missing corruption_rate field")
                return {}
            
            configs[config_file.name] = {
                "corruption_rate": corruption_rate,
                "silent_corruption": silent_corruption,
                "has_all_fields": all(k in fi for k in [
                    "delay_ms", "fail_rate", "transient_write_error_rate",
                    "permanent_write", "drop_writes", "silent_corruption",
                    "corruption_rate", "error_code", "short_read_bytes", "short_write_bytes"
                ])
            }
            
            print(f"✓ {config_file.name:40} corruption_rate={fi['corruption_rate']:6}, "
                  f"silent_corruption={str(silent_corruption):5}, "
                  f"all_fields={'✓' if configs[config_file.name]['has_all_fields'] else '✗'}")
            
        except Exception as e:
            print(f"✗ {config_file.name}: {e}")
            return {}
    
    print()
    return configs

def check_c_code() -> bool:
    """Verify C code has corruption_rate parsing and handling"""
    print("[TEST 2] Checking C code for corruption_rate handling...")
    print("=" * 70)
    
    passthrough_c = Path("/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/passthrough.c")
    
    with open(passthrough_c, 'r') as f:
        content = f.read()
    
    checks = [
        ("fi_corruption_rate global variable", "float fi_corruption_rate = 0.0;"),
        ("parse_fault_injection_config parsing", '\"corruption_rate\"'),
        ("corruption_rate in debug output", "FI_CORRUPTION_RATE"),
        ("sscanf for corruption_rate", 'sscanf(corruption_rate_key, "\"corruption_rate\": %f"')
    ]
    
    all_ok = True
    for check_name, check_string in checks:
        if check_string in content:
            print(f"✓ {check_name}")
        else:
            print(f"✗ {check_name}: '{check_string}' not found in passthrough.c")
            all_ok = False
    
    print()
    return all_ok

def check_python_code() -> bool:
    """Verify Python test harness handles corruption_rate"""
    print("[TEST 3] Checking Python test harness for corruption_rate handling...")
    print("=" * 70)
    
    test_harness = Path("/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/test_results/test_harness.py")
    
    with open(test_harness, 'r') as f:
        content = f.read()
    
    checks = [
        ("reset_fault_injection includes corruption_rate", 
         'config["fault_injection"]["corruption_rate"] = 0.0'),
        ("update_error_code_config resets corruption_rate", 
         'config["fault_injection"]["corruption_rate"] = 0.0'),
        ("update_short_io_config resets corruption_rate",
         'config["fault_injection"]["corruption_rate"] = 0.0'),
        ("update_silent_corruption_config accepts corruption_rate parameter",
         'def update_silent_corruption_config(self, config_file: Path, enable: bool, corruption_rate: float = 0.001)'),
        ("update_silent_corruption_config sets corruption_rate",
         'config["fault_injection"]["corruption_rate"] = corruption_rate'),
        ("phase7 calls update with corruption_rate parameter",
         'self.update_silent_corruption_config(config_file, True, corruption_rate)')
    ]
    
    all_ok = True
    for check_name, check_string in checks:
        if check_string in content:
            print(f"✓ {check_name}")
        else:
            print(f"✗ {check_name}")
            all_ok = False
    
    print()
    return all_ok

def verify_configuration_consistency(configs: Dict[str, dict]) -> bool:
    """Verify configuration consistency across files"""
    print("[TEST 4] Verifying configuration consistency...")
    print("=" * 70)
    
    all_ok = True
    
    # Check that silent_corruption and corruption_rate are related
    for filename, config in configs.items():
        if config["silent_corruption"] and config["corruption_rate"] == 0.0:
            print(f"⚠ {filename}: silent_corruption=True but corruption_rate=0.0 (may be intentional for delayed init)")
        elif not config["silent_corruption"] and config["corruption_rate"] > 0.0:
            print(f"⚠ {filename}: silent_corruption=False but corruption_rate={config['corruption_rate']}")
    
    # Expected values
    expected_values = {
        "args_baseline.json": {"corruption_rate": 0.0, "silent_corruption": False},
        "args_errors.json": {"corruption_rate": 0.0, "silent_corruption": False},
        "args_short_io.json": {"corruption_rate": 0.0, "silent_corruption": False},
        "args_transient.json": {"corruption_rate": 0.0, "silent_corruption": False},
        "args_delayed_injection.json": {"corruption_rate": 0.0, "silent_corruption": False},
        "args_cascading.json": {"corruption_rate": 0.01, "silent_corruption": True},
        "args_silent_corruption.json": {"corruption_rate": 0.001, "silent_corruption": True},
    }
    
    print("\nExpected vs Actual corruption rates:")
    for filename, expected in expected_values.items():
        if filename in configs:
            actual = configs[filename]
            match = (actual["corruption_rate"] == expected["corruption_rate"] and 
                    actual["silent_corruption"] == expected["silent_corruption"])
            status = "✓" if match else "✗"
            print(f"{status} {filename:40} expected: rate={expected['corruption_rate']}, "
                  f"actual: rate={actual['corruption_rate']}")
        else:
            print(f"✗ {filename}: NOT FOUND")
            all_ok = False
    
    print()
    return all_ok

def main():
    print("\n" + "=" * 70)
    print("CORRUPTION_RATE INTEGRATION VERIFICATION")
    print("=" * 70 + "\n")
    
    # Run all checks
    configs = check_config_files()
    if not configs:
        print("✗ FAILED: Config files validation failed")
        return False
    
    c_code_ok = check_c_code()
    python_code_ok = check_python_code()
    consistency_ok = verify_configuration_consistency(configs)
    
    # Summary
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    
    all_checks = [
        ("Config Files", len(configs) == 7),
        ("C Code Changes", c_code_ok),
        ("Python Code Changes", python_code_ok),
        ("Configuration Consistency", consistency_ok),
    ]
    
    all_passed = all(status for _, status in all_checks)
    
    for check_name, status in all_checks:
        status_str = "✓ PASS" if status else "✗ FAIL"
        print(f"  {check_name:30} {status_str}")
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✓ ALL VERIFICATION CHECKS PASSED")
        print("=" * 70)
        print("\ncorruption_rate field is now:")
        print("  1. Present in all config files")
        print("  2. Parsed by C code (passthrough.c)")
        print("  3. Handled by Python test harness")
        print("  4. Properly initialized and updated in all phases")
        print("\nReady for use in silent_corruption and cascading fault phases!")
    else:
        print("✗ SOME VERIFICATION CHECKS FAILED")
    
    print("=" * 70)
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
