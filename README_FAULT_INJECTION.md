# HDF5 Fault Injection Testing with h5dump

This example demonstrates how the h5dump tool reacts to various types of corrupted HDF5 files using fault injection.

## Files

- **create_hdf5_file.py**: Generates test HDF5 files with various data types and structures
- **fault_injector.py**: Injects different types of faults into HDF5 files
- **test_h5dump_faults.sh**: Main test script that runs h5dump against corrupted files

## Fault Types

1. **Signature Corruption**: Overwrites the HDF5 file signature (first 8 bytes)
   - Expected: h5dump immediately rejects the file as invalid HDF5

2. **Header Corruption**: Corrupts bytes in the file header
   - Expected: h5dump fails when parsing metadata

3. **Truncation**: Cuts off the file prematurely
   - Expected: h5dump reports incomplete or missing data structures

4. **Data Corruption**: Corrupts bytes within dataset values
   - Expected: h5dump may succeed reading metadata but show corrupted values

## Running the Tests

```bash
chmod +x test_h5dump_faults.sh
./test_h5dump_faults.sh
```

## Expected Error Messages

- **Signature mismatch**: "unable to find a valid HDF5 file signature"
- **Header corruption**: "unable to read..." or "truncated..." messages
- **Data issues**: May display corrupted values or checksums failures

## Requirements

- h5dump (from HDF5 tools)
- Python 3 with h5py library
- Bash shell

Install dependencies:
```bash
# Ubuntu/Debian
sudo apt-get install hdf5-tools python3-h5py

# macOS
brew install hdf5
pip3 install h5py
```
