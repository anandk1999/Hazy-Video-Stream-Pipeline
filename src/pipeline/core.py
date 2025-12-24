"""
Real-time Video Processing Pipeline
Handles video ingestion, frame processing, and output encoding
"""

import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Callable, Union
import time
from queue import Queue, Full, Empty
from threading import Thread, Event
import sys
sys.path.append(str(Path(__file__).parent.parent))

from inference.engine import InferenceEngine, create_demo_engine


class VideoStreamPipeline:
    """
    High-performance video dehazing pipeline
    
    Features:
    - Multi-threaded architecture (reader, processor, writer)
    - Frame batching for GPU efficiency
    - Backpressure handling
    - Real-time metrics tracking
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        batch_size: int = 4,
        queue_size: int = 32,
        use_gpu: bool = True,
        target_fps: Optional[int] = None,
        on_stats_update: Optional[Callable] = None
    ):
        """
        Initialize video processing pipeline
        
        Args:
            model_path: Path to ONNX model file
            batch_size: Number of frames to batch for inference
            queue_size: Maximum queue size for frames
            use_gpu: Whether to use GPU acceleration
            target_fps: Target output FPS (None = match input)
            on_stats_update: Callback for statistics updates
        """
        self.batch_size = batch_size
        self.queue_size = queue_size
        self.target_fps = target_fps
        self.on_stats_update = on_stats_update
        
        # Initialize inference engine
        if model_path:
            self.engine = InferenceEngine(model_path, use_gpu=use_gpu)
        else:
            self.engine = create_demo_engine()
        
        # Queues
        self.input_queue = Queue(maxsize=queue_size)
        self.output_queue = Queue(maxsize=queue_size)
        
        # Control
        self.stop_event = Event()
        self.threads = []
        
        # Statistics
        self.stats = {
            'frames_processed': 0,
            'frames_dropped': 0,
            'total_latency_ms': 0,
            'fps': 0.0,
            'avg_latency_ms': 0.0,
            'processing_time_ms': 0.0
        }
        self.stats_lock = Thread()
        self.start_time = None
    
    def process_video(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        display: bool = False,
        max_frames: Optional[int] = None
    ) -> dict:
        """
        Process video file
        
        Args:
            input_path: Path to input video
            output_path: Path to output video (None = no save)
            display: Whether to display real-time preview
            max_frames: Maximum frames to process (None = all)
        
        Returns:
            Processing statistics dictionary
        """
        print(f"\n🎬 Processing video: {input_path}")
        
        # Open input video
        cap = cv2.VideoCapture(input_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video: {input_path}")
        
        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        print(f"   Resolution: {width}x{height}")
        print(f"   FPS: {fps:.2f}")
        print(f"   Total frames: {total_frames}")
        
        # Initialize output video writer
        out = None
        if output_path:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out_fps = self.target_fps if self.target_fps else fps
            out = cv2.VideoWriter(output_path, fourcc, out_fps, (width, height))
        
        # Reset statistics
        self.start_time = time.time()
        self.stats = {
            'frames_processed': 0,
            'frames_dropped': 0,
            'total_latency_ms': 0,
            'fps': 0.0,
            'avg_latency_ms': 0.0,
            'processing_time_ms': 0.0
        }
        
        # Process frames
        frame_count = 0
        batch = []
        
        print("\n⚡ Processing frames...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # Check max frames limit
            if max_frames and frame_count > max_frames:
                break
            
            # Add to batch
            batch.append(frame)
            
            # Process batch when full
            if len(batch) >= self.batch_size:
                self._process_batch(batch, out, display)
                batch = []
            
            # Progress update
            if frame_count % 30 == 0:
                elapsed = time.time() - self.start_time
                current_fps = frame_count / elapsed if elapsed > 0 else 0
                print(f"\r   Processed: {frame_count}/{total_frames} frames | "
                      f"FPS: {current_fps:.1f} | "
                      f"Latency: {self.stats['avg_latency_ms']:.1f}ms", end='')
        
        # Process remaining frames
        if batch:
            self._process_batch(batch, out, display)
        
        # Cleanup
        cap.release()
        if out:
            out.release()
        if display:
            cv2.destroyAllWindows()
        
        # Final statistics
        total_time = time.time() - self.start_time
        self.stats['fps'] = frame_count / total_time if total_time > 0 else 0
        
        print(f"\n\n✅ Processing complete!")
        print(f"   Total frames: {frame_count}")
        print(f"   Total time: {total_time:.2f}s")
        print(f"   Average FPS: {self.stats['fps']:.2f}")
        print(f"   Average latency: {self.stats['avg_latency_ms']:.2f}ms")
        if output_path:
            print(f"   Output saved: {output_path}")
        
        return self.stats
    
    def _process_batch(self, batch: list, out: Optional[cv2.VideoWriter], display: bool):
        """Process a batch of frames"""
        # Run inference
        start_time = time.perf_counter()
        dehazed_frames, latency_ms = self.engine.infer_batch(batch, return_latency=True)
        processing_time = (time.perf_counter() - start_time) * 1000
        
        # Update statistics
        self.stats['frames_processed'] += len(batch)
        self.stats['total_latency_ms'] += latency_ms
        self.stats['avg_latency_ms'] = self.stats['total_latency_ms'] / self.stats['frames_processed']
        self.stats['processing_time_ms'] = processing_time
        
        # Write/display frames
        for i, dehazed_frame in enumerate(dehazed_frames):
            # Write to output
            if out:
                out.write(dehazed_frame)
            
            # Display
            if display:
                # Side-by-side comparison
                hazy = batch[i]
                comparison = self._create_comparison_view(hazy, dehazed_frame)
                cv2.imshow('Dehazing Pipeline - Press Q to quit', comparison)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    return
        
        # Callback for stats
        if self.on_stats_update:
            self.on_stats_update(self.stats)
    
    def _create_comparison_view(self, hazy: np.ndarray, dehazed: np.ndarray) -> np.ndarray:
        """Create side-by-side comparison view"""
        h, w = hazy.shape[:2]
        
        # Resize if too large
        max_width = 1920
        if w > max_width // 2:
            scale = (max_width // 2) / w
            new_w = int(w * scale)
            new_h = int(h * scale)
            hazy = cv2.resize(hazy, (new_w, new_h))
            dehazed = cv2.resize(dehazed, (new_w, new_h))
            h, w = hazy.shape[:2]
        
        # Create comparison
        comparison = np.hstack([hazy, dehazed])
        
        # Add labels
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(comparison, 'Hazy Input', (10, 30), font, 1, (0, 255, 0), 2)
        cv2.putText(comparison, 'Dehazed Output', (w + 10, 30), font, 1, (0, 255, 0), 2)
        
        # Add stats
        stats_text = f"FPS: {self.stats['fps']:.1f} | Latency: {self.stats['avg_latency_ms']:.1f}ms"
        cv2.putText(comparison, stats_text, (10, h - 10), font, 0.6, (255, 255, 255), 2)
        
        return comparison
    
    def process_stream(
        self,
        source: Union[str, int] = 0,
        output_path: Optional[str] = None,
        display: bool = True,
        simulate_realtime: bool = False
    ):
        """
        Process real-time video stream (webcam, RTSP, or video file)
        
        Args:
            source: Video source (0 for webcam, URL for RTSP/HTTP, path for video file)
            output_path: Path to save output video (optional)
            display: Whether to display real-time preview
            simulate_realtime: If True and source is a file, simulate real-time playback
        """
        # Detect if source is a file
        is_file = isinstance(source, str) and Path(source).exists()
        
        print(f"\n📹 Starting real-time stream processing...")
        print(f"   Source: {source}")
        if is_file and simulate_realtime:
            print(f"   Mode: Video file with real-time simulation")
        elif is_file:
            print(f"   Mode: Video file (fast processing)")
        else:
            print(f"   Mode: Live stream")
        
        # Open stream
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            raise ValueError(f"Cannot open stream: {source}")
        
        # Get properties
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if is_file else 0
        
        print(f"   Resolution: {width}x{height}")
        print(f"   FPS: {fps:.2f}")
        if total_frames > 0:
            print(f"   Total frames: {total_frames}")
        print(f"\n   Press 'Q' to stop...\n")
        
        # Initialize output
        out = None
        if output_path:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        # Reset statistics
        self.start_time = time.time()
        self.stats = {
            'frames_processed': 0,
            'frames_dropped': 0,
            'total_latency_ms': 0,
            'fps': 0.0,
            'avg_latency_ms': 0.0,
            'processing_time_ms': 0.0
        }
        
        batch = []
        frame_count = 0
        
        # For real-time simulation
        frame_time = 1.0 / fps if simulate_realtime and is_file else 0
        last_frame_time = time.time()
        
        try:
            while True:
                # Real-time simulation: wait for next frame time
                if frame_time > 0:
                    current_time = time.time()
                    time_since_last = current_time - last_frame_time
                    if time_since_last < frame_time:
                        time.sleep(frame_time - time_since_last)
                    last_frame_time = time.time()
                
                ret, frame = cap.read()
                if not ret:
                    print("\n⚠️  Stream ended")
                    break
                
                frame_count += 1
                batch.append(frame)
                
                # Process batch
                if len(batch) >= self.batch_size:
                    self._process_batch(batch, out, display)
                    batch = []
                    
                    # Update FPS
                    elapsed = time.time() - self.start_time
                    self.stats['fps'] = frame_count / elapsed if elapsed > 0 else 0
                
                # Progress for file streaming
                if is_file and frame_count % 30 == 0 and total_frames > 0:
                    progress = (frame_count / total_frames) * 100
                    print(f"\r   Progress: {frame_count}/{total_frames} ({progress:.1f}%) | "
                          f"FPS: {self.stats['fps']:.1f} | "
                          f"Latency: {self.stats['avg_latency_ms']:.1f}ms", end='')
                
                # Check for quit
                if display and cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\n\n⏹️  Stopped by user")
                    break
        
        except KeyboardInterrupt:
            print("\n\n⏹️  Stopped by user")
        
        finally:
            # Process remaining frames
            if batch:
                self._process_batch(batch, out, False)
            
            # Cleanup
            cap.release()
            if out:
                out.release()
            if display:
                cv2.destroyAllWindows()
            
            print(f"\n✅ Stream processing complete")
            print(f"   Total frames: {frame_count}")
            print(f"   Average FPS: {self.stats['fps']:.2f}")
            print(f"   Average latency: {self.stats['avg_latency_ms']:.2f}ms")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Video Dehazing Pipeline',
        epilog='''
Examples:
  # Batch process video file (fastest)
  python %(prog)s --input video.mp4 --output dehazed.mp4 --display

  # Stream from video file (real-time simulation)
  python %(prog)s --input video.mp4 --stream --realtime --display

  # Stream from webcam
  python %(prog)s --input 0 --stream --display

  # Stream from RTSP camera
  python %(prog)s --input rtsp://camera-ip/stream --stream --display
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--input', type=str, help='Input source (video path, webcam index, or stream URL)')
    parser.add_argument('--output', type=str, help='Output video path')
    parser.add_argument('--model', type=str, help='ONNX model path')
    parser.add_argument('--batch-size', type=int, default=4, help='Batch size (default: 4)')
    parser.add_argument('--display', action='store_true', help='Display real-time preview')
    parser.add_argument('--stream', action='store_true', help='Stream processing mode (use with video files or cameras)')
    parser.add_argument('--realtime', action='store_true', help='Simulate real-time playback for video files (only with --stream)')
    parser.add_argument('--max-frames', type=int, help='Max frames to process (batch mode only)')
    
    args = parser.parse_args()
    
    if not args.input:
        print("❌ Please provide --input (video path, webcam index, or stream URL)\n")
        parser.print_help()
        exit(1)
    
    # Create pipeline
    pipeline = VideoStreamPipeline(
        model_path=args.model,
        batch_size=args.batch_size
    )
    
    # Determine processing mode
    is_webcam = args.input.isdigit()
    is_file = not is_webcam and Path(args.input).exists()
    
    # Process
    if args.stream:
        # Stream mode: works with webcam, RTSP, or video files
        source = int(args.input) if is_webcam else args.input
        pipeline.process_stream(
            source, 
            args.output, 
            args.display,
            simulate_realtime=args.realtime
        )
    elif is_file:
        # Batch mode: only for video files
        pipeline.process_video(args.input, args.output, args.display, args.max_frames)
    else:
        # If not a file and not stream mode, assume it's a stream source
        print("⚠️  Non-file source detected. Using stream mode automatically.")
        pipeline.process_stream(args.input, args.output, args.display)
