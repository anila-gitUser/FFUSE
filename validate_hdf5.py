#!/usr/bin/env python3
import h5py
import sys

try:
    f = h5py.File('/home/anila/fuse_test/backing/test_baseline.h5', 'r')
    print('File structure:')
    for k in f.keys():
        print(f'  {k}')
    
    print('\nDatasets:')
    for k in f.keys():
        if isinstance(f[k], h5py.Dataset):
            print(f'  /{k}: shape={f[k].shape}, dtype={f[k].dtype}')
        elif isinstance(f[k], h5py.Group):
            for sub_k in f[k].keys():
                if isinstance(f[k][sub_k], h5py.Dataset):
                    print(f'  /{k}/{sub_k}: shape={f[k][sub_k].shape}, dtype={f[k][sub_k].dtype}')
    
    f.close()
    print('\nNo HDF5 errors - file is valid and readable')
    sys.exit(0)
except Exception as e:
    print(f'ERROR: {e}')
    sys.exit(1)