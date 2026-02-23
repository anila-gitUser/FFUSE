import sys

def corrupt_hdf5_signature(filename):
    """Corrupt the HDF5 file signature to make it unreadable."""
    with open(filename, 'r+b') as f:
        # HDF5 signature is at offset 0: \211HDF\r\n\032\n
        f.seek(0)
        f.write(b'\x00BADDATA')
    print(f"Corrupted HDF5 signature in {filename}")

def corrupt_hdf5_header(filename, offset=8, num_bytes=4):
    """Corrupt bytes in the HDF5 header."""
    with open(filename, 'r+b') as f:
        f.seek(offset)
        f.write(b'\xFF' * num_bytes)
    print(f"Corrupted {num_bytes} bytes at offset {offset} in {filename}")

def truncate_hdf5_file(filename, size_kb=2):
    """Truncate the HDF5 file to simulate incomplete write."""
    with open(filename, 'r+b') as f:
        f.truncate(size_kb * 1024)
    print(f"Truncated {filename} to {size_kb}KB")

def corrupt_random_chunk(filename, offset=100):
    """Corrupt a random chunk of data in the file."""
    with open(filename, 'r+b') as f:
        f.seek(offset)
        f.write(b'\xDE\xAD\xBE\xEF')
    print(f"Corrupted data chunk at offset {offset} in {filename}")

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python fault_injector.py <filename> <fault_type>")
        print("Fault types: signature, header, truncate, data")
        sys.exit(1)
    
    filename = sys.argv[1]
    fault_type = sys.argv[2]
    
    if fault_type == 'signature':
        corrupt_hdf5_signature(filename)
    elif fault_type == 'header':
        corrupt_hdf5_header(filename)
    elif fault_type == 'truncate':
        truncate_hdf5_file(filename)
    elif fault_type == 'data':
        corrupt_random_chunk(filename)
    else:
        print(f"Unknown fault type: {fault_type}")
