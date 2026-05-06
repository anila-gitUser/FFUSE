# GDB initialization file for FUSE debugging
# Copy to ~/.gdbinit or use with: gdb -x .gdbinit

# Set sysroot and library paths for proper symbol loading
set sysroot /
set solib-search-path /usr/lib/x86_64-linux-gnu

# Load shared library symbols automatically
set solib-absolute-prefix /usr

# Pagination settings
set pagination off
set height 0
set width 0

# Enhance backtrace
set backtrace limit 40
set print frame-arguments all

# Pretty printing
set print pretty on
set print array on
set print array-indexes on

#_symbol loading confirmation
set verbose off

# Common breakpoints for FUSE debugging
define setup_fuse_breakpoints
  break xmp_read
  break xmp_write
  break parse_fault_injection_config
  break inject_fault_path
  printf "✓ FUSE breakpoints set\n"
end

# Show fault injection status
define show_fault_status
  printf "\n=== Fault Injection Status ===\n"
  printf "Fail rate: %d (0-100%%)\n", fi_fail_rate
  printf "Delay: %d ms\n", fi_delay_ms
  printf "Error code: %d\n", fi_error_code
  printf "Transient error rate: %f\n", fi_transient_write_error_rate
  printf "Silent corruption: %d\n", fi_silent_corruption
  printf "Drop writes: %d\n", fi_drop_writes
  printf "Short read bytes: %d\n", fi_short_read_bytes
  printf "Short write bytes: %d\n", fi_short_write_bytes
  printf "============================\n\n"
end

# Quick check if running in baseline mode
define verify_baseline_mode
  if (fi_fail_rate == 0 && fi_delay_ms == 0 && fi_error_code == 0)
    printf "✓ BASELINE MODE CONFIRMED (no fault injection)\n"
  else
    printf "✗ FAULT INJECTION ACTIVE!\n"
    show_fault_status
  end
end

printf "✓ GDB configured for FUSE debugging\n"
printf "  Use: setup_fuse_breakpoints - Set FUSE breakpoints\n"
printf "  Use: show_fault_status - Show fault injection configuration\n"
printf "  Use: verify_baseline_mode - Check if baseline mode is active\n"