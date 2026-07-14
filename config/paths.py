"""
Configuration and path management for fault_injection_fuse project
Provides portable paths that work across different environments
"""

import os
from pathlib import Path
import json


def get_project_root():
    """
    Get the project root directory using the location of this config file.
    This makes paths portable across different machines.
    """
    return Path(__file__).resolve().parent.parent


def get_test_results_dir():
    """
    Get the test results directory.
    Default: project_root/test_results_data (to avoid conflict with test_results script directory)
    Can be overridden via environment variable: FAULT_INJECTION_RESULTS_DIR
    """
    env_dir = os.environ.get("FAULT_INJECTION_RESULTS_DIR")
    if env_dir:
        return Path(env_dir)
    
    # Get project root (parent of config directory)
    project_root = Path(__file__).resolve().parent.parent
    return project_root / "test_results_data"


def get_config_dir():
    """Get the configuration directory"""
    return Path(__file__).resolve().parent / "config"


def get_test_data_dir():
    """Get the test data directory"""
    return Path(__file__).resolve().parent / "test"


def get_graphs_dir():
    """Get the graphs output directory"""
    return Path(__file__).resolve().parent / "graphs"


def get_workloads_dir():
    """Get the workloads directory"""
    return Path(__file__).resolve().parent / "workloads"


# Default paths for backward compatibility
PROJECT_ROOT = get_project_root()
TEST_RESULTS_DIR = get_test_results_dir()
CONFIG_DIR = get_config_dir()
TEST_DATA_DIR = get_test_data_dir()
GRAPHS_DIR = get_graphs_dir()
WORKLOADS_DIR = get_workloads_dir()

# Common file paths
MERGED_RESULTS_FILE = TEST_RESULTS_DIR / "test_results_merged.json"
FINDINGS_FILE = TEST_RESULTS_DIR / "research_findings.json"
REPORT_FILE = TEST_RESULTS_DIR / "report.html"


def get_merged_results_path():
    """Get the merged results JSON file path"""
    return get_test_results_dir() / "test_results_merged.json"


def get_report_output_path():
    """Get the default report output path"""
    return get_test_results_dir() / "report.html"


def get_fuse_mount_path():
    """
    Get the FUSE mount path.
    Default: /tmp/fuse_mount_test
    Can be overridden via environment variable: FAULT_INJECTION_MOUNT_DIR
    """
    env_mount = os.environ.get("FAULT_INJECTION_MOUNT_DIR")
    if env_mount:
        return Path(env_mount)
    
    return Path("/tmp/fuse_mount_test")