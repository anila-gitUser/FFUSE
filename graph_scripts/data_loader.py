"""
Unified data loader for all graph scripts
Reads from /home/anila/test_results folder and calculates metrics
"""

import json
from pathlib import Path
from collections import defaultdict


def load_test_results(results_file="/home/anila/test_results/test_results_merged.json"):
    """Load test results from JSON file"""
    with open(results_file, 'r') as f:
        return json.load(f)


def get_phase_mapping():
    """Returns mapping of phase keys to display labels"""
    return {
        'baseline': 'Baseline',
        'short_io': 'Short I/O',
        'cascading': 'Cascading',
        'delayed_injection': 'Delayed Inj.',
        'errors': 'Errors',
        'transient': 'Transient',
        'silent_corruption': 'Silent Corrupt.',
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
    """Calculate data integrity rate for both workloads"""
    results = data.get('test_results', [])
    
    # LAMMPS data integrity
    lammps_results = [r for r in results if r.get('workload_type') == 'lammps']
    lammps_integrity = sum(1 for r in lammps_results if r.get('data_integrity_ok'))
    lammps_rate = (lammps_integrity / len(lammps_results) * 100) if lammps_results else 0
    
    # ResNet-50 data integrity
    resnet_results = [r for r in results if r.get('workload_type') == 'resnet50']
    resnet_integrity = sum(1 for r in resnet_results if r.get('data_integrity_ok'))
    resnet_rate = (resnet_integrity / len(resnet_results) * 100) if resnet_results else 0
    
    return lammps_rate, resnet_rate


def calculate_fiore_score(data, workload_type):
    """
    Calculate FIORE (Fault Injection Occurrence & Recovery Efficacy) score
    FIORE = (crash_rate + silent_failure_rate) / 100
    Lower score is better (more fault tolerant)
    """
    results = data.get('test_results', [])
    
    workload_results = [r for r in results if r.get('workload_type') == workload_type]
    
    if not workload_results:
        return 0.0
    
    # Count crashes and silent failures
    crashes = sum(1 for r in workload_results if r.get('application_crashed'))
    silent = sum(1 for r in workload_results if r.get('silent_failure'))
    total = len(workload_results)
    
    crash_rate = (crashes / total) if total > 0 else 0
    silent_rate = (silent / total) if total > 0 else 0
    
    # FIORE score combines crash and silent failure rates
    fiore = crash_rate + (silent_rate * 0.5)  # Silent failures weighted less
    
    return fiore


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
        "Short\nI/O",
        "Cascading",
        "Delayed\nInj.",
        "Errors",
        "Transient",
        "Silent\nCorrupt.",
    ]
