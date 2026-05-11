"""
ResNet-50 workload helper functions for test harness.

This module provides helper functions to prepare environment, run training,
and analyze results for ResNet-50 on CIFAR-10.
"""

import os
import torch
import torchvision
from pathlib import Path


def check_environment() -> dict:
    """
    Check if PyTorch environment is properly set up.
    
    Returns:
        dict: Environment status with keys: available, version, cuda_available
    """
    try:
        import torch
        import torchvision
        
        return {
            'available': True,
            'version': torch.__version__,
            'cuda_available': torch.cuda.is_available(),
            'torchvision_version': torchvision.__version__
        }
    except ImportError as e:
        return {
            'available': False,
            'error': str(e)
        }


def prepare_directories(mount_dir: Path) -> dict:
    """
    Prepare directories for ResNet training.
    
    Args:
        mount_dir: Path to FUSE mount directory
        
    Returns:
        dict: Directory paths and status
    """
    resnet_dir = mount_dir / "resnet_baseline"
    resnet_dir.mkdir(parents=True, exist_ok=True)
    
    checkpoint_dir = resnet_dir / "checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    data_dir = resnet_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    
    return {
        'resnet_dir': resnet_dir,
        'checkpoint_dir': checkpoint_dir,
        'data_dir': data_dir,
        'prepared': True
    }


def build_training_command(script_path: Path, data_dir: Path, checkpoint_dir: Path,
                          batch_size: int = 128, num_batches: int = 100,
                          checkpoint_interval: int = 10, learning_rate: float = 0.01) -> str:
    """
    Build command to run ResNet training.
    
    Args:
        script_path: Path to training script
        data_dir: Path to data directory
        checkpoint_dir: Path to checkpoint directory
        batch_size: Batch size for training
        num_batches: Number of batches to train
        checkpoint_interval: Save checkpoint every N batches
        learning_rate: Learning rate
        
    Returns:
        str: Command string
    """
    return f"python3 {script_path} " \
           f"--data-dir {data_dir} " \
           f"--checkpoint-dir {checkpoint_dir} " \
           f"--batch-size {batch_size} " \
           f"--num-batches {num_batches} " \
           f"--checkpoint-interval {checkpoint_interval} " \
           f"--learning-rate {learning_rate}"


def analyze_checkpoints(checkpoint_dir: Path) -> dict:
    """
    Analyze checkpoint files to verify training completion.
    
    Args:
        checkpoint_dir: Path to checkpoint directory
        
    Returns:
        dict: Analysis results with keys: total_checkpoints, expected_checkpoints,
              final_model_exists, checkpoint_files
    """
    try:
        checkpoint_files = sorted(list(checkpoint_dir.glob("checkpoint_*.pt")))
        final_model = checkpoint_dir / "final_model.pt"
        
        return {
            'total_checkpoints': len(checkpoint_files),
            'checkpoint_files': checkpoint_files,
            'final_model_exists': final_model.exists(),
            'final_model_path': final_model if final_model.exists() else None
        }
    except Exception as e:
        return {
            'error': str(e),
            'total_checkpoints': 0
        }


def parse_training_output(output: str) -> dict:
    """
    Parse ResNet training output to extract metrics.
    
    Args:
        output: String output from training script
        
    Returns:
        dict: Parsed metrics including batches, checkpoints, loss
    """
    import re
    
    metrics = {
        'batches': 0,
        'checkpoints_saved': 0,
        'final_loss': None,
        'avg_batch_time': None,
        'total_time': None
    }
    
    for line in output.split('\\n'):
        if 'Total batches:' in line:
            match = re.search(r'Total batches: (\d+)', line)
            if match:
                metrics['batches'] = int(match.group(1))
        
        elif 'Checkpoints saved:' in line:
            match = re.search(r'Checkpoints saved: (\d+)', line)
            if match:
                metrics['checkpoints_saved'] = int(match.group(1))
        
        elif 'Average loss:' in line:
            match = re.search(r'Average loss: ([\d.]+)', line)
            if match:
                metrics['final_loss'] = float(match.group(1))
        
        elif 'Average batch time:' in line:
            match = re.search(r'Average batch time: ([\d.]+) ms', line)
            if match:
                metrics['avg_batch_time'] = float(match.group(1))
        
        elif 'Total time:' in line:
            match = re.search(r'Total time: ([\d.]+) seconds', line)
            if match:
                metrics['total_time'] = float(match.group(1))
    
    return metrics