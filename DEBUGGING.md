# FUSE Filesystem Debugging Guide

## Overview
This guide explains how to effectively debug the passthrough FUSE filesystem.

## Key Insight
**FUSE daemons must stay responsive.** If you pause a FUSE process with a debugger breakpoint, any filesystem operations will timeout with "Transport endpoint is not connected". This is by design.

---

## Debugging Workflow

### Option 1: Using fprintf() for Printf Debugging (Recommended)
This is the simplest and most reliable approach for FUSE.

1. **Add debug output** in your code where needed:
   ```c
   fprintf(stderr, "[DEBUG] xmp_write: size=%zu, offset=%lld\n", size, offset);
   ```

2. **Build**: Press Ctrl+Shift+B or run task "build passthrough"

3. **Run in terminal**:
   ```bash
   FI_DELAY_MS=60 ./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing /home/anila/fuse_test/mount
   ```

4. **Access from another terminal**:
   ```bash
   ls -la /home/anila/fuse_test/mount/
   echo "test" > /home/anila/fuse_test/mount/test.txt
   ```

5. **View debug output** in the first terminal where you started passthrough

---

### Option 2: Using GDB with Attach (Advanced)

**Terminal 1** - Start passthrough:
```bash
./debug_fuse.sh start
```

**Terminal 2** - Attach debugger and set breakpoints:
```bash
# Or use VS Code: F5 → "Debug FUSE (Attach)" → pick process
gdb -p $(pgrep -f "passthrough.*fuse_test/mount")
(gdb) break xmp_write
(gdb) continue
```

**Terminal 3** - Trigger filesystem operations:
```bash
echo "test" > /home/anila/fuse_test/mount/test.txt
```

When breakpoint hits in Terminal 2, you can inspect:
```bash
(gdb) bt                    # Stack trace
(gdb) frame 0               # Switch frame
(gdb) p size                # Print variable
(gdb) continue              # Resume
```

---

### Option 3: Using strace (Non-Blocking Tracing)

See all system calls without stopping execution:
```bash
strace -f -e trace=open,read,write,pread,pwrite -o trace.log \
    ./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing /home/anila/fuse_test/mount &

# Access filesystem in another terminal
echo "test" > /home/anila/fuse_test/mount/test.txt

# View traces
tail -f trace.log
```

---

## VS Code Tasks

Use Ctrl+Shift+D to run tasks:

- **build passthrough** - Compile with debug symbols
- **run passthrough terminal** - Start daemon via helper script
- **cleanup fuse mount** - Unmount the filesystem (do this if hung)
- **access mount (ls)** - List mount contents
- **test write to mount** - Write a test file

---

## Cleanup

If filesystem gets stuck:
```bash
sudo umount -l /home/anila/fuse_test/mount
```

Or use VS Code task: **cleanup fuse mount**

---

## Environment Variables

Control fault injection via:
```bash
FI_DELAY_MS=60               # Add 60ms delay to operations
FI_FAIL_RATE=10              # 10% failure rate
FI_DROP_WRITES=1             # Drop all writes
FI_TRANSIENT_WRITE_ERROR_RATE=0.1  # 10% transient write errors
```

Example:
```bash
FI_DELAY_MS=100 FI_FAIL_RATE=5 ./passthrough -f -o modules=subdir,subdir=/home/anila/fuse_test/backing /home/anila/fuse_test/mount
```

---

## Troubleshooting

### "Transport endpoint is not connected"
- Daemon crashed or is unresponsive
- Solution: `sudo umount -l /home/anila/fuse_test/mount` then restart

### Breakpoints not hitting
- Make sure you built with `-g` flag (included by default)
- Breakpoints only trigger if code path is executed
- Access the filesystem from another terminal to trigger operations

### Process stuck in futex()
- This means it's waiting on a mutex/condition variable
- Usually indicates a deadlock in the code
- Use `strace` to see what it's blocked on

### "max_threads" warning
- Harmless warning about fault injection settings
- Safe to ignore
