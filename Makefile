CC = gcc
CFLAGS = -Wall -Wextra -I. -g
LDFLAGS = -o

# Targets
all: hdf5_test_passthrough

hdf5_test_passthrough: hdf5_test_passthrough.c hdf5_fault_injector.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) $@

test: hdf5_test_passthrough
	python3 create_hdf5_file.py
	./hdf5_test_passthrough

clean:
	rm -f hdf5_test_passthrough *.o test_*.h5

.PHONY: all test clean
