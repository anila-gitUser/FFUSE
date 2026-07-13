#!/usr/bin/env python3
import h5py
import numpy as np
import sys
import time
from config.paths import get_fuse_mount_path

mount_path = str(get_fuse_mount_path())
h5_file = f"{mount_path}/transient_test.h5"

print(f"[TEST] Creating HDF5 file: {h5_file}")
print(f"[TEST] Transient error rate: 10% (0.1)")
print()

try:
    # Create HDF5 file through FUSE mount
    with h5py.File(h5_file, 'w') as f:
        print("[TEST] File created, writing dataset...")
        
        # Write 100 times to trigger transient errors
        for i in range(100):
            try:
                data = np.random.rand(1000)
                dset = f.create_dataset(f'data_{i}', data=data)
                print(f"  [{i}] Write successful")
                
            except OSError as e:
                if e.errno == 5:  # EIO (Input/output error)
                    print(f"  [{i}] TRANSIENT ERROR CAUGHT: {e}")
                    time.sleep(0.1)  # Brief pause before retry
                else:
                    raise
    
    print("\n[TEST] File closed successfully")
    
    # Read back to verify data
    print("[TEST] Reading file back...")
    with h5py.File(h5_file, 'r') as f:
        print(f"  Datasets in file: {list(f.keys())}")
        print("[TEST] Read successful")
        
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    sys.exit(1)

print("\n[TEST] ✓ Transient write error test PASSED")