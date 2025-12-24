"""
FastAPI REST API Server for Video Dehazing
Provides endpoints for video processing and real-time streaming
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn
from pathlib import Path
import tempfile
import shutil
import asyncio
import cv2
import numpy as np
import json
import time
import sys

sys.path.append(str(Path(__file__).parent.parent))
from pipeline.core import VideoStreamPipeline
from inference.engine import create_demo_engine

# Initialize FastAPI app
app = FastAPI(
    title="Video Dehazing API",
    description="Real-time video dehazing pipeline for maritime and aviation safety",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global pipeline instance
pipeline: Optional[VideoStreamPipeline] = None
model_path: Optional[str] = None


class ProcessVideoRequest(BaseModel):
    """Request model for video processing"""
    batch_size: Optional[int] = 4
    max_frames: Optional[int] = None


class ProcessVideoResponse(BaseModel):
    """Response model for video processing"""
    output_path: str
    stats: dict


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    model_loaded: bool
    gpu_available: bool


@app.on_event("startup")
async def startup_event():
    """Initialize pipeline on startup"""
    global pipeline, model_path
    
    # Check for model in default location
    default_model_path = Path("models/unet_dehazing.onnx")
    if default_model_path.exists():
        model_path = str(default_model_path)
        print(f"✅ Found model: {model_path}")
    else:
        print("⚠️  No model found, using demo mode")
        model_path = None
    
    # Initialize pipeline
    pipeline = VideoStreamPipeline(model_path=model_path, batch_size=4)
    
    print("✅ API server initialized")


@app.get("/", response_class=FileResponse)
async def root():
    """Serve main web interface"""
    web_path = Path(__file__).parent.parent / "web" / "index.html"
    if web_path.exists():
        return FileResponse(web_path)
    return {"message": "Video Dehazing API - Use /docs for API documentation"}


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    import torch
    
    return HealthResponse(
        status="healthy",
        model_loaded=model_path is not None,
        gpu_available=torch.cuda.is_available()
    )


@app.post("/api/v1/dehaze/video", response_model=ProcessVideoResponse)
async def dehaze_video(
    file: UploadFile = File(...),
    batch_size: int = 4,
    max_frames: Optional[int] = None
):
    """
    Process uploaded video file
    
    Args:
        file: Video file to process
        batch_size: Batch size for inference
        max_frames: Maximum frames to process (optional)
    
    Returns:
        Processed video path and statistics
    """
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    # Validate file type
    if not file.content_type.startswith('video/'):
        raise HTTPException(status_code=400, detail="File must be a video")
    
    # Create temp directory
    temp_dir = Path(tempfile.mkdtemp())
    
    try:
        # Save uploaded file
        input_path = temp_dir / f"input_{file.filename}"
        with open(input_path, 'wb') as f:
            shutil.copyfileobj(file.file, f)
        
        # Process video
        output_path = temp_dir / f"dehazed_{file.filename}"
        
        # Update pipeline batch size
        pipeline.batch_size = batch_size
        
        stats = pipeline.process_video(
            str(input_path),
            str(output_path),
            display=False,
            max_frames=max_frames
        )
        
        return ProcessVideoResponse(
            output_path=str(output_path),
            stats=stats
        )
    
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/download/{filename}")
async def download_video(filename: str):
    """
    Download processed video
    
    Args:
        filename: Name of the processed video file
    
    Returns:
        Video file
    """
    # Search in temp directories
    for temp_dir in Path(tempfile.gettempdir()).glob("tmp*"):
        file_path = temp_dir / filename
        if file_path.exists():
            return FileResponse(
                file_path,
                media_type="video/mp4",
                filename=filename
            )
    
    raise HTTPException(status_code=404, detail="File not found")


@app.websocket("/ws/stream")
async def websocket_stream(websocket: WebSocket):
    """
    WebSocket endpoint for real-time video streaming
    Receives frames, processes them, and sends back dehazed frames
    """
    await websocket.accept()
    
    if not pipeline:
        await websocket.send_json({"error": "Pipeline not initialized"})
        await websocket.close()
        return
    
    print("📡 WebSocket connection established")
    
    try:
        while True:
            # Receive frame data
            data = await websocket.receive_bytes()
            
            # Decode frame
            nparr = np.frombuffer(data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                await websocket.send_json({"error": "Invalid frame data"})
                continue
            
            # Process frame
            start_time = time.perf_counter()
            dehazed_frame, latency_ms = pipeline.engine.infer(frame, return_latency=True)
            total_latency_ms = (time.perf_counter() - start_time) * 1000
            
            # Encode dehazed frame
            _, buffer = cv2.imencode('.jpg', dehazed_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            
            # Send response
            response = {
                'frame': buffer.tobytes().hex(),
                'latency_ms': round(latency_ms, 2),
                'total_latency_ms': round(total_latency_ms, 2),
                'fps': round(1000 / total_latency_ms, 2) if total_latency_ms > 0 else 0
            }
            
            await websocket.send_json(response)
    
    except WebSocketDisconnect:
        print("📡 WebSocket connection closed")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
        await websocket.send_json({"error": str(e)})


@app.get("/api/v1/stats")
async def get_stats():
    """Get current pipeline statistics"""
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    return pipeline.stats


# Mount static files
web_dir = Path(__file__).parent.parent / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


def run_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """
    Run the API server
    
    Args:
        host: Host to bind to
        port: Port to bind to
        reload: Enable auto-reload for development
    """
    print(f"\n🚀 Starting Video Dehazing API Server")
    print(f"   URL: http://{host}:{port}")
    print(f"   Docs: http://{host}:{port}/docs")
    print(f"   Web UI: http://{host}:{port}")
    
    uvicorn.run(
        "api.server:app" if reload else app,
        host=host,
        port=port,
        reload=reload
    )


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Video Dehazing API Server')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8000, help='Port to bind to')
    parser.add_argument('--reload', action='store_true', help='Enable auto-reload')
    parser.add_argument('--model', type=str, help='Path to ONNX model')
    
    args = parser.parse_args()
    
    if args.model:
        model_path = args.model
    
    run_server(args.host, args.port, args.reload)
