from config.paths import get_test_results_dir, get_merged_results_path
#!/usr/bin/env python3
"""
Framework Initialization Checker - Verify everything is in place
"""

import os
import sys
from pathlib import Path
from datetime import datetime

def check_files():
    """Check all required files exist"""
    base_path = Path(str(get_project_root()))
    
    required_docs = [
        "QUICKSTART.md",
        "TESTING_WORKFLOW.md", 
        "RESEARCH_PAPER_WORKFLOW.md",
        "INDEX.md"
    ]
    
    required_scripts = [
        "test_results/orchestrate_tests.sh",
        "test_results/test_harness.py",
        "test_results/analyze_results.py",
        "test_results/generate_fault_configs.py",
        "test_results/sample_tests.py",
        "test_results/QUICKREF.sh"
    ]
    
    print("="*80)
    print("HDF5 FAULT INJECTION TESTING FRAMEWORK - INITIALIZATION CHECK")
    print("="*80)
    print()
    
    # Check documentation
    print("📚 Documentation Files:")
    all_docs_ok = True
    for doc in required_docs:
        path = base_path / doc
        status = "✓" if path.exists() else "✗"
        print(f"  {status} {doc}")
        if not path.exists():
            all_docs_ok = False
    
    print()
    
    # Check scripts
    print("🔧 Test Framework Scripts:")
    all_scripts_ok = True
    for script in required_scripts:
        path = base_path / script
        exists = path.exists()
        executable = os.access(path, os.X_OK) if exists else False
        status = "✓" if exists and executable else ("⚠" if exists else "✗")
        print(f"  {status} {script}")
        if not exists or not executable:
            all_scripts_ok = False
    
    print()
    
    # Check directories
    print("📁 Directories:")
    required_dirs = [
        "/home/anila/test_results/configs",
        "/home/anila/test_results/logs",
        "/home/anila/test_results/reports",
        "/home/anila/test_results/data"
    ]
    
    all_dirs_ok = True
    for dir_path in required_dirs:
        path = Path(dir_path)
        exists = path.exists()
        status = "✓" if exists else "✗"
        rel_path = dir_path.replace("/home/anila/", "~/")
        print(f"  {status} {rel_path}/")
        if not exists:
            all_dirs_ok = False
    
    print()
    
    # Summary
    if all_docs_ok and all_scripts_ok and all_dirs_ok:
        print("✓ ALL SYSTEMS READY FOR TESTING!")
        print()
        print("Next steps:")
        print("  1. Read: cat QUICKSTART.md")
        print("  2. Run:  ./test_results/orchestrate_tests.sh all")
        print("  3. Wait: ~40 minutes for results")
        print("  4. View: python3 test_results/analyze_results.py")
        return True
    else:
        print("⚠ SOME COMPONENTS MISSING")
        if not all_scripts_ok:
            print()
            print("To fix script permissions:")
            print("  chmod +x /home/anila/Documents/PhD_Research/Codes/fault_injection_fuse/test_results/*.{py,sh}")
        if not all_dirs_ok:
            print()
            print("To create missing directories:")
            print("  mkdir -p /home/anila/test_results/{configs,logs,reports,data}")
        return False

if __name__ == "__main__":
    success = check_files()
    sys.exit(0 if success else 1)
