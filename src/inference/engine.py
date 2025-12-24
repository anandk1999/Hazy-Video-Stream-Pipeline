"""
Optimized Inference Engine
Supports ONNX Runtime and optional TensorRT for maximum performance
"""

import numpy as np
import onnxruntime as ort
import cv2
from pathlib import Path
from typing import Union, Tuple, Optional
import time


class InferenceEngine:
    """
    High-performance inference engine for video dehazing
    
    Features:
    - ONNX Runtime with GPU acceleration
    - Efficient preprocessing pipeline
    - Batch processing support
    - Model warmup for consistent latency
    """
    
    def __init__(
        self,
        model_path: str,
        input_size: Tuple[int, int] = (256, 256),
        use_gpu: bool = True,
        warmup_iterations: int = 10
    ):
        """
        Initialize inference engine
        
        Args:
            model_path: Path to ONNX model file
            input_size: Model input size (height, width)
            use_gpu: Whether to use GPU acceleration
            warmup_iterations: Number of warmup runs
        """
        self.model_path = Path(model_path)
        self.input_size = input_size
        self.use_gpu = use_gpu
        
        if not self.model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")
        
        # Initialize ONNX Runtime session
        self._init_session()
        
        # Warmup model
        self._warmup(warmup_iterations)
        
        print(f"✅ Inference engine initialized")
        print(f"   Model: {self.model_path.name}")
        print(f"   Input size: {input_size}")
        print(f"   Provider: {self.session.get_providers()[0]}")
    
    def _init_session(self):
        """Initialize ONNX Runtime inference session"""
        # Set execution providers
        providers = []
        if self.use_gpu:
            providers.append('CUDAExecutionProvider')
        providers.append('CPUExecutionProvider')
        
        # Session options for performance
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        sess_options.intra_op_num_threads = 4
        sess_options.inter_op_num_threads = 4
        
        # Create session
        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=sess_options,
            providers=providers
        )
        
        # Get input/output names
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
    
    def _warmup(self, iterations: int):
        """
        Warmup model for consistent performance
        
        Args:
            iterations: Number of warmup iterations
        """
        if iterations <= 0:
            return
        
        print(f"🔥 Warming up model ({iterations} iterations)...")
        dummy_input = np.random.randn(1, 3, *self.input_size).astype(np.float32)
        
        for _ in range(iterations):
            self.session.run([self.output_name], {self.input_name: dummy_input})
        
        print("✅ Warmup complete")
    
    def preprocess(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocess frame for model input
        
        Args:
            frame: Input frame (H, W, 3) in BGR format
        
        Returns:
            Preprocessed tensor (1, 3, H, W) in RGB format, normalized to [0, 1]
        """
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Resize to model input size
        frame_resized = cv2.resize(frame_rgb, self.input_size, interpolation=cv2.INTER_LINEAR)
        
        # Normalize to [0, 1]
        frame_normalized = frame_resized.astype(np.float32) / 255.0
        
        # Convert to CHW format and add batch dimension
        frame_tensor = np.transpose(frame_normalized, (2, 0, 1))  # HWC -> CHW
        frame_batch = np.expand_dims(frame_tensor, axis=0)  # Add batch dim
        
        return frame_batch
    
    def postprocess(self, output: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
        """
        Postprocess model output to image
        
        Args:
            output: Model output tensor (1, 3, H, W)
            target_size: Target output size (width, height)
        
        Returns:
            Output frame (H, W, 3) in BGR format
        """
        # Remove batch dimension and convert CHW -> HWC
        output = output[0].transpose(1, 2, 0)  # (3, H, W) -> (H, W, 3)
        
        # Clip to [0, 1] and convert to uint8
        output = np.clip(output, 0, 1)
        output = (output * 255).astype(np.uint8)
        
        # Resize to target size
        if output.shape[:2][::-1] != target_size:
            output = cv2.resize(output, target_size, interpolation=cv2.INTER_LINEAR)
        
        # Convert RGB to BGR
        output_bgr = cv2.cvtColor(output, cv2.COLOR_RGB2BGR)
        
        return output_bgr
    
    def infer(self, frame: np.ndarray, return_latency: bool = False) -> Union[np.ndarray, Tuple[np.ndarray, float]]:
        """
        Run inference on a single frame
        
        Args:
            frame: Input frame (H, W, 3) in BGR format
            return_latency: Whether to return inference latency
        
        Returns:
            Dehazed frame (H, W, 3) in BGR format
            Optionally: (frame, latency_ms)
        """
        original_size = (frame.shape[1], frame.shape[0])  # (width, height)
        
        # Preprocess
        input_tensor = self.preprocess(frame)
        
        # Run inference
        start_time = time.perf_counter()
        output = self.session.run([self.output_name], {self.input_name: input_tensor})[0]
        latency_ms = (time.perf_counter() - start_time) * 1000
        
        # Postprocess
        output_frame = self.postprocess(output, original_size)
        
        if return_latency:
            return output_frame, latency_ms
        return output_frame
    
    def infer_batch(self, frames: list, return_latency: bool = False) -> Union[list, Tuple[list, float]]:
        """
        Run inference on a batch of frames
        
        Args:
            frames: List of input frames (H, W, 3) in BGR format
            return_latency: Whether to return inference latency
        
        Returns:
            List of dehazed frames
            Optionally: (frames, total_latency_ms)
        """
        if not frames:
            return [] if not return_latency else ([], 0.0)
        
        # Store original sizes
        original_sizes = [(f.shape[1], f.shape[0]) for f in frames]
        
        # Preprocess all frames
        input_tensors = [self.preprocess(frame) for frame in frames]
        batch_input = np.concatenate(input_tensors, axis=0)
        
        # Run inference
        start_time = time.perf_counter()
        batch_output = self.session.run([self.output_name], {self.input_name: batch_input})[0]
        latency_ms = (time.perf_counter() - start_time) * 1000
        
        # Postprocess all frames
        output_frames = []
        for i, original_size in enumerate(original_sizes):
            output_frame = self.postprocess(batch_output[i:i+1], original_size)
            output_frames.append(output_frame)
        
        if return_latency:
            return output_frames, latency_ms
        return output_frames


def create_demo_engine(model_path: Optional[str] = None) -> InferenceEngine:
    """
    Create inference engine for demo purposes
    
    If no model is provided, creates a dummy model for testing
    
    Args:
        model_path: Path to ONNX model (optional)
    
    Returns:
        InferenceEngine instance
    """
    if model_path and Path(model_path).exists():
        return InferenceEngine(model_path)
    
    # Create dummy model for testing
    print("⚠️  No model provided, creating demo passthrough engine")
    
    class DemoEngine:
        """Dummy engine that returns input (for testing pipeline)"""
        
        def __init__(self):
            self.input_size = (256, 256)
        
        def infer(self, frame: np.ndarray, return_latency: bool = False):
            # Simple passthrough with slight blur to simulate processing
            output = cv2.GaussianBlur(frame, (3, 3), 0)
            latency_ms = 10.0  # Simulated latency
            
            if return_latency:
                return output, latency_ms
            return output
        
        def infer_batch(self, frames: list, return_latency: bool = False):
            outputs = [self.infer(f, False) for f in frames]
            latency_ms = 10.0 * len(frames)
            
            if return_latency:
                return outputs, latency_ms
            return outputs
    
    return DemoEngine()


if __name__ == '__main__':
    # Test inference engine
    import sys
    
    if len(sys.argv) > 1:
        model_path = sys.argv[1]
        engine = InferenceEngine(model_path)
    else:
        print("Creating demo engine...")
        engine = create_demo_engine()
    
    # Test single frame
    test_frame = np.random.randint(0, 255, (720, 1280, 3), dtype=np.uint8)
    output, latency = engine.infer(test_frame, return_latency=True)
    
    print(f"\n📊 Single frame test:")
    print(f"   Input shape: {test_frame.shape}")
    print(f"   Output shape: {output.shape}")
    print(f"   Latency: {latency:.2f} ms")
    print(f"   Throughput: {1000/latency:.1f} FPS")
    
    # Test batch
    test_batch = [test_frame] * 4
    outputs, batch_latency = engine.infer_batch(test_batch, return_latency=True)
    
    print(f"\n📊 Batch test (batch_size=4):")
    print(f"   Total latency: {batch_latency:.2f} ms")
    print(f"   Per-frame latency: {batch_latency/4:.2f} ms")
    print(f"   Throughput: {4000/batch_latency:.1f} FPS")
