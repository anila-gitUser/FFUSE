"""
Unified data loader for all graph scripts
Reads from $FAULT_INJECTION_RESULTS_DIR folder and calculates metrics
"""

import json
from pathlib import Path
from collections import defaultdict
from math import sqrt
from config.paths import get_test_results_dir, get_merged_results_path

import json
from pathlib import Path
from collections import defaultdict
from math import sqrt


def load_test_results(results_file=str(get_merged_results_path())):
    """Load test results from JSON file"""
    with open(results_file, 'r') as f:
        return json.load(f)


def get_phase_mapping():
    """Returns mapping of phase keys to display labels"""
    return {
        'baseline': 'Baseline',
        'errors': 'Error Injection',
        'short_io': 'Short I/O',
        'transient': 'Transient Errors',
        'cascading': 'Cascading',
        'delayed_injection': 'Delayed Injection',
        'silent_corruption': 'Silent Corruption',
    }


def get_crash_rates_by_phase(data):
    """
    Calculate crash rates by phase for both LAMMPS and ResNet-50
    Returns: (phases_list, lammps_crash_list, resnet_crash_list)
    """
    results = data.get('test_results', [])
    phase_mapping = get_phase_mapping()
    phases = list(phase_mapping.keys())
    
    # Calculate crash rates for each phase
    stats = defaultdict(lambda: {'total': 0, 'crashed': 0})
    
    for result in results:
        workload = result.get('workload_type')
        phase = result.get('phase')
        key = f"{workload}_{phase}"
        stats[key]['total'] += 1
        if result.get('application_crashed'):
            stats[key]['crashed'] += 1
    
    lammps_crash = []
    resnet_crash = []
    
    for phase in phases:
        lammps_key = f"lammps_{phase}"
        resnet_key = f"resnet50_{phase}"
        
        lammps_total = stats[lammps_key]['total']
        lammps_crashed = stats[lammps_key]['crashed']
        lammps_rate = (lammps_crashed / lammps_total * 100) if lammps_total > 0 else 0
        lammps_crash.append(lammps_rate)
        
        resnet_total = stats[resnet_key]['total']
        resnet_crashed = stats[resnet_key]['crashed']
        resnet_rate = (resnet_crashed / resnet_total * 100) if resnet_total > 0 else 0
        resnet_crash.append(resnet_rate)
    
    return phases, lammps_crash, resnet_crash


def get_overall_crash_rate(data):
    """Calculate overall crash rate for both workloads"""
    results = data.get('test_results', [])
    
    # Overall LAMMPS
    lammps_results = [r for r in results if r.get('workload_type') == 'lammps']
    lammps_crashes = sum(1 for r in lammps_results if r.get('application_crashed'))
    lammps_rate = (lammps_crashes / len(lammps_results) * 100) if lammps_results else 0
    
    # Overall ResNet-50
    resnet_results = [r for r in results if r.get('workload_type') == 'resnet50']
    resnet_crashes = sum(1 for r in resnet_results if r.get('application_crashed'))
    resnet_rate = (resnet_crashes / len(resnet_results) * 100) if resnet_results else 0
    
    return lammps_rate, resnet_rate


def get_silent_failure_rate(data):
    """Calculate silent failure rate for both workloads"""
    results = data.get('test_results', [])
    
    # LAMMPS silent failure
    lammps_results = [r for r in results if r.get('workload_type') == 'lammps']
    lammps_silent = sum(1 for r in lammps_results if r.get('silent_failure'))
    lammps_rate = (lammps_silent / len(lammps_results) * 100) if lammps_results else 0
    
    # ResNet-50 silent failure
    resnet_results = [r for r in results if r.get('workload_type') == 'resnet50']
    resnet_silent = sum(1 for r in resnet_results if r.get('silent_failure'))
    resnet_rate = (resnet_silent / len(resnet_results) * 100) if resnet_results else 0
    
    return lammps_rate, resnet_rate


def get_data_integrity_rate(data):
    """Calculate data integrity rate for both workloads using hash-based method with operation-based fallback"""
    results = data.get('test_results', [])
    
    # LAMMPS data integrity
    lammps_results = [r for r in results if r.get('workload_type') == 'lammps']
    
    # Try hash-based method first
    lammps_hash_verified = [r for r in lammps_results if r.get('baseline_hash') and r.get('result_hash')]
    if lammps_hash_verified:
        lammps_integrity = sum(1 for r in lammps_hash_verified if not r.get('hash_mismatch', False))
        lammps_rate = (lammps_integrity / len(lammps_hash_verified) * 100) if lammps_hash_verified else 0
    else:
        # Fallback to operation-based method
        lammps_integrity = sum(1 for r in lammps_results if r.get('data_integrity_ok'))
        lammps_rate = (lammps_integrity / len(lammps_results) * 100) if lammps_results else 0
    
    # ResNet-50 data integrity
    resnet_results = [r for r in results if r.get('workload_type') == 'resnet50']
    
    # Try hash-based method first
    resnet_hash_verified = [r for r in resnet_results if r.get('baseline_hash') and r.get('result_hash')]
    if resnet_hash_verified:
        resnet_integrity = sum(1 for r in resnet_hash_verified if not r.get('hash_mismatch', False))
        resnet_rate = (resnet_integrity / len(resnet_hash_verified) * 100) if resnet_hash_verified else 0
    else:
        # Fallback to operation-based method
        resnet_integrity = sum(1 for r in resnet_results if r.get('data_integrity_ok'))
        resnet_rate = (resnet_integrity / len(resnet_results) * 100) if resnet_results else 0
    
    return lammps_rate, resnet_rate


def wilson_interval(successes, total, z=1.96):
    """Return Wilson score interval for a proportion."""
    if total <= 0:
        return 0.0, 0.0

    p = successes / total
    denom = 1 + (z * z) / total
    center = (p + (z * z) / (2 * total)) / denom
    margin = (z / denom) * sqrt((p * (1 - p) / total) + ((z * z) / (4 * total * total)))
    lower = max(0.0, center - margin)
    upper = min(1.0, center + margin)
    return lower, upper


def get_fiore_stats(data, workload_type):
    """Return FIORE score plus raw counts and Wilson confidence interval."""
    results = data.get('test_results', [])
    workload_results = [r for r in results if r.get('workload_type') == workload_type]

    if not workload_results:
        return {
            'total_tests': 0,
            'failures_without_info': 0,
            'fiore_score': 0.0,
            'ci_lower': 0.0,
            'ci_upper': 0.0,
        }

    total = len(workload_results)
    failures_without_info = sum(
        1 for r in workload_results
        if r.get('application_crashed') and not r.get('error_reported')
    )
    fiore = failures_without_info / total if total > 0 else 0.0
    ci_lower, ci_upper = wilson_interval(failures_without_info, total)

    return {
        'total_tests': total,
        'failures_without_info': failures_without_info,
        'fiore_score': fiore,
        'ci_lower': ci_lower,
        'ci_upper': ci_upper,
    }


def calculate_fiore_score(data, workload_type):
    """
    Calculate FIORE (Fault Injection Occurrence & Recovery Efficacy) score
    Paper definition: FIORE = (Failures without error reporting) / (Total test cases)
    Lower score is better (closer to 0)
    """
    return get_fiore_stats(data, workload_type)['fiore_score']


def get_survival_rates_by_phase(data):
    """
    Get survival rates (100 - crash_rate) for radar chart
    Returns: (phases_list, lammps_survival, resnet_survival)
    """
    phases, lammps_crash, resnet_crash = get_crash_rates_by_phase(data)
    
    lammps_survival = [100 - rate for rate in lammps_crash]
    resnet_survival = [100 - rate for rate in resnet_crash]
    
    return phases, lammps_survival, resnet_survival


def get_phase_display_labels():
    """Get display labels for phases (shortened for compact graphs)"""
    return [
        "Baseline",
        "Error\nInjection",
        "Short\nI/O",
        "Transient\nErrors",
        "Cascading",
        "Delayed\nInjection",
        "Silent\nCorruption",
    ]
