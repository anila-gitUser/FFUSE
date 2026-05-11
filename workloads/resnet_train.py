#!/usr/bin/env python3
"""
PyTorch ResNet-50 training on CIFAR-10 with checkpoint I/O.

This script trains ResNet-50 on CIFAR-10 with periodic checkpoint saves
to test I/O resilience under fault injection.

Checkpoints are saved to .pt format (PyTorch native format) every N batches.
"""

import torch
import torch.nn as nn
import torch.optim as optim
import torchvision
import torchvision.transforms as transforms
from torchvision.models import resnet50
import time
import sys
from pathlib import Path


def get_device():
    """Get device (CPU for this study)"""
    return torch.device("cpu")


def get_data_loaders(data_dir: str, batch_size: int = 128, num_workers: int = 2):
    """
    Load CIFAR-10 dataset with standard preprocessing.
    
    Args:
        data_dir: Directory to cache CIFAR-10
        batch_size: Batch size for training
        num_workers: Number of data loading workers
        
    Returns:
        train_loader: PyTorch DataLoader for training set
    """
    transform = transforms.Compose([
        transforms.RandomHorizontalFlip(),
        transforms.RandomCrop(32, padding=4),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.4914, 0.4822, 0.4465],
            std=[0.2023, 0.1994, 0.2010]
        )
    ])
    
    train_dataset = torchvision.datasets.CIFAR10(
        root=data_dir,
        train=True,
        download=True,
        transform=transform
    )
    
    train_loader = torch.utils.data.DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=False
    )
    
    return train_loader


def create_model(device):
    """
    Create ResNet-50 model adapted for CIFAR-10.
    
    Args:
        device: torch.device
        
    Returns:
        model: ResNet-50 with final layer modified for CIFAR-10 (10 classes)
    """
    model = resnet50(weights=torchvision.models.ResNet50_Weights.IMAGENET1K_V1)
    
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, 10)
    
    model = model.to(device)
    return model


def save_checkpoint(model, optimizer, epoch, batch, loss_history, checkpoint_dir):
    """
    Save model checkpoint to .pt format (PyTorch native).
    
    Args:
        model: nn.Module to save
        optimizer: torch.optim.Optimizer state
        epoch: Current epoch
        batch: Current batch number
        loss_history: List of losses so far
        checkpoint_dir: Directory for checkpoints (on FUSE mount)
    """
    checkpoint_path = Path(checkpoint_dir) / f"checkpoint_epoch{epoch}_batch{batch}.pt"
    
    checkpoint = {
        'epoch': epoch,
        'batch': batch,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
        'loss_history': loss_history,
        'timestamp': time.time()
    }
    
    torch.save(checkpoint, str(checkpoint_path))
    
    return str(checkpoint_path)


def train_epoch(model, train_loader, criterion, optimizer, device,
                checkpoint_interval, checkpoint_dir, epoch_num):
    """
    Train model for one epoch with periodic checkpoint saves.
    
    Args:
        model: nn.Module
        train_loader: DataLoader for training data
        criterion: Loss function
        optimizer: Optimizer
        device: torch.device
        checkpoint_interval: Save checkpoint every N batches
        checkpoint_dir: Directory for checkpoints
        epoch_num: Current epoch number
        
    Returns:
        dict: Training statistics including loss and checkpoint info
    """
    model.train()
    
    total_loss = 0.0
    total_samples = 0
    loss_history = []
    checkpoint_paths = []
    batch_times = []
    
    start_epoch = time.time()
    
    for batch_idx, (inputs, targets) in enumerate(train_loader):
        batch_start = time.time()
        
        inputs = inputs.to(device)
        targets = targets.to(device)
        
        outputs = model(inputs)
        loss = criterion(outputs, targets)
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        
        batch_time = (time.time() - batch_start) * 1000
        batch_times.append(batch_time)
        
        total_loss += loss.item() * inputs.size(0)
        total_samples += inputs.size(0)
        
        loss_history.append(loss.item())
        
        if (batch_idx + 1) % checkpoint_interval == 0:
            ckpt_path = save_checkpoint(
                model, optimizer, epoch_num, batch_idx,
                loss_history, checkpoint_dir
            )
            checkpoint_paths.append(ckpt_path)
            print(f"  [Checkpoint {len(checkpoint_paths)}] "
                  f"Epoch {epoch_num}, Batch {batch_idx}, Loss: {loss.item():.4f}")
        
        if (batch_idx + 1) % 10 == 0:
            avg_loss = total_loss / total_samples
            print(f"  [Batch {batch_idx+1}] Avg Loss: {avg_loss:.4f}, "
                  f"Batch Time: {batch_time:.2f}ms")
    
    epoch_time = time.time() - start_epoch
    avg_loss = total_loss / total_samples
    avg_batch_time = sum(batch_times) / len(batch_times) if batch_times else 0
    
    return {
        "epoch": epoch_num,
        "total_batches": batch_idx + 1,
        "total_samples": total_samples,
        "total_loss": total_loss,
        "avg_loss": avg_loss,
        "epoch_time_seconds": epoch_time,
        "avg_batch_time_ms": avg_batch_time,
        "checkpoints_saved": len(checkpoint_paths),
        "checkpoint_paths": checkpoint_paths,
        "loss_history": loss_history
    }


def main():
    """Main training entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="PyTorch ResNet-50 training on CIFAR-10 with checkpoint I/O"
    )
    parser.add_argument("--data-dir", default="/tmp/cifar10_data",
                        help="Directory to cache CIFAR-10")
    parser.add_argument("--checkpoint-dir", default="/tmp/resnet_checkpoints",
                        help="Directory to save checkpoints (FUSE mount)")
    parser.add_argument("--batch-size", type=int, default=128,
                        help="Batch size for training")
    parser.add_argument("--num-batches", type=int, default=100,
                        help="Number of batches to train")
    parser.add_argument("--checkpoint-interval", type=int, default=10,
                        help="Save checkpoint every N batches")
    parser.add_argument("--learning-rate", type=float, default=0.01,
                        help="Learning rate")
    
    args = parser.parse_args()
    
    device = get_device()
    Path(args.data_dir).mkdir(parents=True, exist_ok=True)
    Path(args.checkpoint_dir).mkdir(parents=True, exist_ok=True)
    
    print("[ResNet] Loading CIFAR-10 dataset...")
    train_loader = get_data_loaders(args.data_dir, args.batch_size)
    
    print("[ResNet] Creating ResNet-50 model...")
    model = create_model(device)
    
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=args.learning_rate, momentum=0.9)
    
    print(f"[ResNet] Starting training: {args.num_batches} batches")
    print(f"[ResNet] Checkpoint interval: every {args.checkpoint_interval} batches")
    
    limited_train_loader = torch.utils.data.DataLoader(
        train_loader.dataset,
        batch_size=args.batch_size,
        sampler=torch.utils.data.SequentialSampler(
            torch.utils.data.Subset(
                train_loader.dataset,
                range(min(args.num_batches * args.batch_size, len(train_loader.dataset)))
            )
        ),
        pin_memory=False
    )
    
    start_time = time.time()
    stats = train_epoch(model, limited_train_loader, criterion, optimizer,
                        device, args.checkpoint_interval, args.checkpoint_dir, epoch_num=1)
    total_time = time.time() - start_time
    
    print("\\n" + "="*80)
    print("TRAINING COMPLETE")
    print("="*80)
    print(f"Total time: {total_time:.2f} seconds")
    print(f"Total batches: {stats['total_batches']}")
    print(f"Total samples: {stats['total_samples']}")
    print(f"Average loss: {stats['avg_loss']:.4f}")
    print(f"Checkpoints saved: {stats['checkpoints_saved']}")
    print(f"Average batch time: {stats['avg_batch_time_ms']:.2f} ms")
    
    final_checkpoint_path = Path(args.checkpoint_dir) / "final_model.pt"
    torch.save({
        'model_state_dict': model.state_dict(),
        'epoch': 1,
        'total_samples': stats['total_samples'],
        'avg_loss': stats['avg_loss']
    }, str(final_checkpoint_path))
    print(f"Final model saved to: {final_checkpoint_path}")
    
    sys.exit(0)


if __name__ == "__main__":
    main()