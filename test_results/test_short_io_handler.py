#!/usr/bin/env python3
"""
Test application that handles short I/O by retrying.
This simulates what a robust application should do.
"""
import sys
import os

def read_with_retry(filepath, expected_size=4096):
    """Read file with retry logic for short reads."""
    with open(filepath, 'rb') as f:
        total_read = 0
        data = bytearray()
        retry_count = 0
        max_retries = 10

        while total_read < expected_size and retry_count < max_retries:
            chunk = f.read(expected_size - total_read)
            if not chunk:
                break
            bytes_read = len(chunk)
            total_read += bytes_read
            data.extend(chunk)

            if bytes_read == 0:
                break

            retry_count += 1

            if total_read < expected_size:
                print(f"Short read: got {bytes_read} bytes, retrying... (total: {total_read}/{expected_size}, retries: {retry_count})")

        if total_read < expected_size:
            print(f"ERROR: Failed to read full file. Got {total_read}/{expected_size} bytes after {retry_count} retries")
            return None, False
        else:
            print(f"SUCCESS: Read {total_read} bytes after {retry_count} retries")
            return bytes(data), True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 test_short_io_handler.py <filepath> [expected_size]")
        sys.exit(1)

    filepath = sys.argv[1]
    expected_size = int(sys.argv[2]) if len(sys.argv) > 2 else 4096

    print(f"Testing short I/O handling on {filepath} (expecting {expected_size} bytes)")

    data, success = read_with_retry(filepath, expected_size)

    if success and data:
        print(f"File read successfully: {len(data)} bytes")
        sys.exit(0)
    else:
        print(f"Failed to read file")
        sys.exit(1)