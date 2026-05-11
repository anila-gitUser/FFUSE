"""
LAMMPS workload helper functions for test harness.

This module provides helper functions to prepare environment, run simulations,
and analyze results for LAMMPS molecular dynamics simulations.
"""

import os
import subprocess
import re
from pathlib import Path


def check_environment() -> dict:
    """
    Check if LAMMPS environment is properly set up.
    
    Returns:
        dict: Environment status with keys: available, version, mpi_available
    """
    try:
        result = subprocess.run(['mpirun', '--version'], 
                              capture_output=True, text=True, timeout=5)
        mpi_available = result.returncode == 0
        
        result = subprocess.run(['lmp', '-help'], 
                              capture_output=True, text=True, timeout=5)
        lammps_available = result.returncode == 0
        
        if mpi_available:
            version_match = re.search(r'(\d+\.\d+\.\d+)', result.stdout)
            mpi_version = version_match.group(1) if version_match else 'unknown'
        else:
            mpi_version = None
            
        return {
            'available': lammps_available,
            'mpi_available': mpi_available,
            'mpi_version': mpi_version,
            'lammps_version': 'detected' if lammps_available else 'not found'
        }
    except Exception as e:
        return {
            'available': False,
            'error': str(e)
        }


def prepare_directories(mount_dir: Path) -> dict:
    """
    Prepare directories for LAMMPS simulation.
    
    Args:
        mount_dir: Path to FUSE mount directory
        
    Returns:
        dict: Directory paths and status
    """
    lammps_dir = mount_dir / "lammps_baseline"
    lammps_dir.mkdir(parents=True, exist_ok=True)
    
    return {
        'lammps_dir': lammps_dir,
        'prepared': True
    }


def create_input_file(input_template: str, output_path: Path, 
                     num_steps: int = 1000, checkpoint_interval: int = 100) -> Path:
    """
    Create LAMMPS input file from template.
    
    Args:
        input_template: Path to LAMMPS input template file
        output_path: Path where input file should be created
        num_steps: Number of simulation steps
        checkpoint_interval: Interval for checkpoint/restart files
        
    Returns:
        Path: Path to created input file
    """
    with open(input_template, 'r') as f:
        content = f.read()
    
    content = content.replace('${num_steps}', str(num_steps))
    content = content.replace('${checkpoint_interval}', str(checkpoint_interval))
    
    with open(output_path, 'w') as f:
        f.write(content)
    
    return output_path


def build_simulation_command(input_file: Path, output_file: Path, 
                            mpi_ranks: int = 2, timeout: int = 600) -> str:
    """
    Build command to run LAMMPS simulation with MPI.
    
    Args:
        input_file: Path to LAMMPS input file
        output_file: Path to output file
        mpi_ranks: Number of MPI ranks
        timeout: Timeout in seconds
        
    Returns:
        str: Command string
    """
    cmd = f"mpirun -np {mpi_ranks} lmp -in {input_file} -log {output_file}"
    
    if timeout > 0:
        cmd = f"timeout {timeout} {cmd}"
    
    return cmd


def parse_simulation_output(log_file: Path) -> dict:
    """
    Parse LAMMPS log file to extract simulation metrics.
    
    Args:
        log_file: Path to LAMMPS log file
        
    Returns:
        dict: Parsed metrics including steps, temperature, energy
    """
    metrics = {
        'steps_completed': 0,
        'final_temperature': None,
        'final_energy': None,
        'checkpoints_created': 0,
        'simulation_time': None,
        'performance': None
    }
    
    if not log_file.exists():
        return metrics
    
    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()
        
        thermo_section = False
        step_col = temp_col = eng_col = -1
        
        for line in lines:
            if 'Step' in line and 'Temp' in line:
                thermo_section = True
                parts = line.split()
                if 'Step' in parts:
                    step_col = parts.index('Step')
                if 'Temp' in parts:
                    temp_col = parts.index('Temp')
                if 'TotEng' in parts:
                    eng_col = parts.index('TotEng')
                if 'E_pair' in parts:
                    eng_col = parts.index('E_pair')
            
            elif thermo_section and 'Loop' in line:
                break
                
            elif thermo_section and line.strip() and not line.startswith('#'):
                parts = line.split()
                if len(parts) > max(step_col, temp_col, eng_col) and step_col >= 0:
                    try:
                        metrics['steps_completed'] = int(parts[step_col])
                        if temp_col >= 0 and temp_col < len(parts):
                            metrics['final_temperature'] = float(parts[temp_col])
                        if eng_col >= 0 and eng_col < len(parts):
                            metrics['final_energy'] = float(parts[eng_col])
                    except (ValueError, IndexError):
                        pass
        
        checkpoint_files = list(log_file.parent.glob("restart.*"))
        metrics['checkpoints_created'] = len(checkpoint_files)
        
    except Exception as e:
        metrics['error'] = str(e)
    
    return metrics


def analyze_checkpoints(checkpoint_dir: Path) -> dict:
    """
    Analyze LAMMPS checkpoint/restart files.
    
    Args:
        checkpoint_dir: Path to checkpoint directory
        
    Returns:
        dict: Analysis results with keys: total_checkpoints, checkpoint_files
    """
    try:
        checkpoint_files = sorted(list(checkpoint_dir.glob("restart.*")))
        
        timestamps = []
        sizes = []
        for f in checkpoint_files:
            timestamps.append(f.stat().st_mtime)
            sizes.append(f.stat().st_size)
        
        return {
            'total_checkpoints': len(checkpoint_files),
            'checkpoint_files': checkpoint_files,
            'timestamps': timestamps,
            'sizes': sizes,
            'total_size': sum(sizes) if sizes else 0
        }
    except Exception as e:
        return {
            'error': str(e),
            'total_checkpoints': 0
        }