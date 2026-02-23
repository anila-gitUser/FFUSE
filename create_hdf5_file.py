import h5py
import numpy as np

def create_test_hdf5(filename):
    """Create a test HDF5 file with various datasets and groups."""
    with h5py.File(filename, 'w') as f:
        # Create groups
        grp = f.create_group('group1')
        
        # Create datasets with different types
        f.create_dataset('dataset_int', data=np.array([1, 2, 3, 4, 5]))
        f.create_dataset('dataset_float', data=np.array([1.1, 2.2, 3.3]))
        f.create_dataset('dataset_string', data=[b'hello', b'world'])
        
        # Create dataset in group
        grp.create_dataset('nested_data', data=np.arange(20).reshape(4, 5))
        
        # Add attributes
        f.attrs['title'] = 'Test HDF5 File'
        f.attrs['version'] = 1.0
        grp.attrs['description'] = 'Nested group with data'
        
        print(f"Created test HDF5 file: {filename}")

if __name__ == '__main__':
    create_test_hdf5('test_normal.h5')
    create_test_hdf5('test_corrupted.h5')
