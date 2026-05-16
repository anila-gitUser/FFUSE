CC = gcc
CFLAGS = -Wall -Wextra -I. -g
LDFLAGS = -o
FUSE_CFLAGS = $(shell pkg-config --cflags fuse3)
FUSE_LIBS = $(shell pkg-config --libs fuse3)

# Targets
all: hdf5_test_passthrough passthrough

hdf5_test_passthrough: hdf5_test_passthrough.c hdf5_fault_injector.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) $@

passthrough: passthrough.c hdf5_fault_injector.c
	$(CC) $(CFLAGS) $(FUSE_CFLAGS) $^ $(LDFLAGS) $@ $(FUSE_LIBS)

test: hdf5_test_passthrough
	python3 create_hdf5_file.py
	./hdf5_test_passthrough

clean:
	rm -f hdf5_test_passthrough passthrough *.o test_*.h5

.PHONY: all test clean
