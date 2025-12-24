"""
U-Net Model Architecture for Image Dehazing
Uses Segmentation Models PyTorch (SMP) with UnetPlusPlus and ResNet34 encoder
Matches the training architecture from train_v3_color_fix.py
"""

import torch
import torch.nn as nn

try:
    import segmentation_models_pytorch as smp
except ImportError:
    print("⚠️  segmentation_models_pytorch not installed!")
    print("   Install with: pip install segmentation-models-pytorch")
    smp = None


def create_model(
    encoder_name='resnet34',
    encoder_weights='imagenet',
    in_channels=3,
    classes=3,
    checkpoint_path=None,
    device='cuda'
):
    """
    Create UnetPlusPlus model matching the training configuration
    
    Args:
        encoder_name: Encoder backbone (default: 'resnet34')
        encoder_weights: Pre-trained weights (default: 'imagenet')
        in_channels: Number of input channels (default: 3 for RGB)
        classes: Number of output classes (default: 3 for RGB)
        checkpoint_path: Path to .pth checkpoint file
        device: Device to load model on ('cuda' or 'cpu')
    
    Returns:
        model: UnetPlusPlus model ready for inference
    """
    if smp is None:
        raise ImportError("segmentation_models_pytorch is required. Install with: pip install segmentation-models-pytorch")
    
    print(f"🏗️  Building UnetPlusPlus with {encoder_name} encoder...")
    
    # Create model matching training architecture
    model = smp.UnetPlusPlus(
        encoder_name=encoder_name,
        encoder_weights=encoder_weights if checkpoint_path is None else None,  # Don't load ImageNet if loading checkpoint
        in_channels=in_channels,
        classes=classes,
        activation='sigmoid'  # Output in [0, 1] range
    )
    
    # Load checkpoint if provided
    if checkpoint_path:
        print(f"📂 Loading checkpoint from {checkpoint_path}")
        checkpoint = torch.load(checkpoint_path, map_location=device)
        
        # Handle different checkpoint formats
        if isinstance(checkpoint, dict):
            if 'model_state_dict' in checkpoint:
                model.load_state_dict(checkpoint['model_state_dict'])
            elif 'state_dict' in checkpoint:
                model.load_state_dict(checkpoint['state_dict'])
            else:
                model.load_state_dict(checkpoint)
        else:
            model.load_state_dict(checkpoint)
        
        print(f"✅ Loaded checkpoint from {checkpoint_path}")
    
    model = model.to(device)
    model.eval()
    
    return model


# Alias for backward compatibility
UNet = lambda: create_model()

