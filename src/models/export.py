"""
Model Export Utilities
Convert PyTorch models to ONNX format for optimized inference
Supports SMP UnetPlusPlus with ResNet34 encoder
"""

import torch
import onnx
from pathlib import Path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from models.unet import create_model


def export_to_onnx(
    checkpoint_path,
    output_path,
    encoder_name='resnet34',
    input_size=(1, 3, 256, 256),
    opset_version=14,
    simplify=True
):
    """
    Export SMP UnetPlusPlus model to ONNX format
    
    Args:
        checkpoint_path: Path to PyTorch checkpoint (.pth)
        output_path: Output path for ONNX model (.onnx)
        encoder_name: Encoder backbone name (default: 'resnet34')
        input_size: Input tensor size (batch, channels, height, width)
        opset_version: ONNX opset version
        simplify: Whether to simplify the ONNX graph
    """
    print(f"🔄 Loading PyTorch model from {checkpoint_path}")
    
    # Load model with SMP architecture
    device = 'cpu'  # Export on CPU for compatibility
    
    try:
        model = create_model(
            encoder_name=encoder_name,
            encoder_weights=None,  # Don't load ImageNet weights
            checkpoint_path=checkpoint_path,
            device=device
        )
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("\n💡 Make sure you have installed: pip install segmentation-models-pytorch")
        raise
    
    model.eval()
    
    # Create dummy input (normalized with ImageNet stats)
    print(f"📝 Creating dummy input with shape {input_size}")
    dummy_input = torch.randn(*input_size)
    
    # Export to ONNX
    print(f"📦 Exporting to ONNX (opset {opset_version})...")
    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        export_params=True,
        opset_version=opset_version,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
    )
    
    # Verify ONNX model
    print("✅ Verifying ONNX model...")
    onnx_model = onnx.load(output_path)
    onnx.checker.check_model(onnx_model)
    
    # Simplify if requested
    if simplify:
        try:
            import onnxsim
            print("🔧 Simplifying ONNX model...")
            model_simp, check = onnxsim.simplify(onnx_model)
            if check:
                onnx.save(model_simp, output_path)
                print("✅ Model simplified successfully")
            else:
                print("⚠️  Simplification check failed, using original model")
        except ImportError:
            print("⚠️  onnxsim not installed, skipping simplification")
            print("   Install with: pip install onnx-simplifier")
    
    # Get model size
    size_mb = Path(output_path).stat().st_size / (1024 * 1024)
    print(f"\n✅ Export complete!")
    print(f"   Output: {output_path}")
    print(f"   Size: {size_mb:.2f} MB")
    
    return output_path


def benchmark_onnx_model(onnx_path, num_runs=100):
    """
    Benchmark ONNX model inference speed
    
    Args:
        onnx_path: Path to ONNX model
        num_runs: Number of inference runs for benchmarking
    """
    import onnxruntime as ort
    import numpy as np
    import time
    
    print(f"\n⚡ Benchmarking ONNX model: {onnx_path}")
    
    # Create inference session
    providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
    session = ort.InferenceSession(onnx_path, providers=providers)
    
    provider = session.get_providers()[0]
    print(f"   Using: {provider}")
    
    # Prepare input
    input_name = session.get_inputs()[0].name
    input_shape = session.get_inputs()[0].shape
    input_shape = [1 if isinstance(d, str) else d for d in input_shape]
    dummy_input = np.random.randn(*input_shape).astype(np.float32)
    
    # Warmup
    print("   Warming up...")
    for _ in range(10):
        session.run(None, {input_name: dummy_input})
    
    # Benchmark
    print(f"   Running {num_runs} iterations...")
    latencies = []
    
    for _ in range(num_runs):
        start = time.perf_counter()
        session.run(None, {input_name: dummy_input})
        end = time.perf_counter()
        latencies.append((end - start) * 1000)  # Convert to ms
    
    # Results
    latencies = np.array(latencies)
    print(f"\n📊 Benchmark Results:")
    print(f"   Mean latency: {latencies.mean():.2f} ms")
    print(f"   Min latency:  {latencies.min():.2f} ms")
    print(f"   Max latency:  {latencies.max():.2f} ms")
    print(f"   P50 latency:  {np.percentile(latencies, 50):.2f} ms")
    print(f"   P95 latency:  {np.percentile(latencies, 95):.2f} ms")
    print(f"   P99 latency:  {np.percentile(latencies, 99):.2f} ms")
    print(f"   Throughput:   {1000 / latencies.mean():.1f} FPS")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Export PyTorch model to ONNX')
    parser.add_argument('--checkpoint', type=str, required=True,
                        help='Path to PyTorch checkpoint')
    parser.add_argument('--output', type=str, default='models/unet_dehazing.onnx',
                        help='Output ONNX path')
    parser.add_argument('--encoder', type=str, default='resnet34',
                        help='Encoder name (default: resnet34)')
    parser.add_argument('--size', type=int, default=256,
                        help='Input image size')
    parser.add_argument('--benchmark', action='store_true',
                        help='Run benchmark after export')
    
    args = parser.parse_args()
    
    # Create output directory
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    
    # Export
    input_size = (1, 3, args.size, args.size)
    onnx_path = export_to_onnx(
        checkpoint_path=args.checkpoint,
        output_path=args.output,
        encoder_name=args.encoder,
        input_size=input_size
    )
    
    # Benchmark
    if args.benchmark:
        benchmark_onnx_model(onnx_path)

