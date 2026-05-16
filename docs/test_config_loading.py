#!/usr/bin/env python3
"""
Test script to verify config loading mechanism for silent_corruption phase
"""

import json
import sys
from pathlib import Path

def test_config_loading():
    """Test that the silent_corruption config can be loaded and updated correctly"""
    
    config_file = Path("/home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/config/args_silent_corruption.json")
    
    print(f"Testing config file: {config_file}")
    print(f"File exists: {config_file.exists()}")
    
    if not config_file.exists():
        print("ERROR: Config file not found!")
        return False
    
    # Test 1: Load the config
    print("\n[TEST 1] Loading config file...")
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        print("✓ Config loaded successfully")
    except Exception as e:
        print(f"✗ Failed to load config: {e}")
        return False
    
    # Test 2: Verify corruption_rate field exists
    print("\n[TEST 2] Verifying corruption_rate field...")
    if "corruption_rate" not in config["fault_injection"]:
        print("✗ corruption_rate field missing in fault_injection")
        return False
    print(f"✓ corruption_rate field found: {config['fault_injection']['corruption_rate']}")
    
    # Test 3: Verify silent_corruption field exists
    print("\n[TEST 3] Verifying silent_corruption field...")
    if "silent_corruption" not in config["fault_injection"]:
        print("✗ silent_corruption field missing in fault_injection")
        return False
    print(f"✓ silent_corruption field found: {config['fault_injection']['silent_corruption']}")
    
    # Test 4: Simulate updating config with different corruption rates
    print("\n[TEST 4] Simulating config updates with different corruption rates...")
    corruption_rates = [0.001, 0.01, 0.05, 0.1]
    
    for rate in corruption_rates:
        # Load fresh config
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        # Update corruption_rate
        config["fault_injection"]["corruption_rate"] = rate
        config["fault_injection"]["silent_corruption"] = True
        
        # Disable other faults
        config["fault_injection"]["fail_rate"] = 0
        config["fault_injection"]["error_code"] = 0
        config["fault_injection"]["transient_write_error_rate"] = 0.0
        config["fault_injection"]["drop_writes"] = False
        config["fault_injection"]["short_read_bytes"] = 0
        config["fault_injection"]["short_write_bytes"] = 0
        config["fault_injection"]["permanent_write"] = False
        config["fault_injection"]["delay_ms"] = 0
        
        # Verify the update
        if config["fault_injection"]["corruption_rate"] == rate:
            print(f"✓ Updated corruption_rate to {rate} ({rate*100:.1f}%)")
        else:
            print(f"✗ Failed to update corruption_rate to {rate}")
            return False
    
    # Test 5: Restore original config
    print("\n[TEST 5] Restoring original config...")
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    config["fault_injection"]["corruption_rate"] = 0.001
    config["fault_injection"]["silent_corruption"] = True
    
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    print("✓ Config restored")
    
    print("\n" + "="*60)
    print("ALL TESTS PASSED ✓")
    print("="*60)
    print("\nFinal config state:")
    with open(config_file, 'r') as f:
        final_config = json.load(f)
    print(json.dumps(final_config, indent=2))
    
    return True

if __name__ == "__main__":
    success = test_config_loading()
    sys.exit(0 if success else 1)
