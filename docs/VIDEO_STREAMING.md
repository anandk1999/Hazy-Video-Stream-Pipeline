# 🎥 Video File Streaming Guide

## Overview

The pipeline supports **three modes** for processing videos:

1. **Batch Processing** (fastest) - Process entire video as fast as possible
2. **Stream from File** (testing) - Process video file frame-by-frame like a stream
3. **Real-Time Simulation** (demo) - Process video file at original FPS for realistic demos

## Usage Examples

### 1. Batch Processing (Default for Files)

**Fastest way to process a complete video file:**

```bash
python src/pipeline/core.py \
    --input examples/hazy_video.mp4 \
    --output outputs/dehazed.mp4 \
    --model models/unet_dehazing.onnx \
    --display
```

**Features:**
- ⚡ Maximum speed - no FPS limiting
- 📊 Progress tracking with frame count
- 💾 Saves complete output video
- 🎯 Best for: Production processing, benchmarking

---

### 2. Stream from Video File (Fast)

**Process video file in streaming mode without FPS limiting:**

```bash
python src/pipeline/core.py \
    --input examples/hazy_video.mp4 \
    --output outputs/dehazed.mp4 \
    --stream \
    --display
```

**Features:**
- 🚀 Fast processing (not FPS-limited)
- 📈 Real-time metrics tracking
- 🔄 Streaming pipeline behavior
- 🎯 Best for: Testing streaming code, pipeline validation

---

### 3. Stream from Video File (Real-Time Simulation)

**Process video file at original FPS to simulate real camera:**

```bash
python src/pipeline/core.py \
    --input examples/hazy_video.mp4 \
    --stream \
    --realtime \
    --display
```

**Features:**
- ⏱️ Matches original video FPS (simulates live camera)
- 📊 Real-time performance metrics
- 🎬 Perfect for demos and presentations
- 🎯 Best for: Showcasing to recruiters, realistic testing

**Example:** 30 FPS video will process at exactly 30 FPS (even if GPU can go faster)

---

### 4. Webcam Streaming

**Process live webcam feed:**

```bash
python src/pipeline/core.py \
    --input 0 \
    --stream \
    --display
```

---

### 5. RTSP Camera Streaming

**Process RTSP network camera:**

```bash
python src/pipeline/core.py \
    --input rtsp://192.168.1.100:554/stream \
    --stream \
    --display
```

---

## Comparison Table

| Mode | Command Flag | FPS Control | Best For |
|------|-------------|-------------|----------|
| **Batch** | (none) | Max speed | Production processing |
| **Stream (Fast)** | `--stream` | No limit | Testing streaming pipeline |
| **Stream (Real-Time)** | `--stream --realtime` | Match original | Demos, realistic testing |
| **Webcam** | `--stream` (with device) | Camera FPS | Live camera input |
| **RTSP** | `--stream` (with URL) | Stream FPS | Network cameras |

---

## When to Use Each Mode

### Use **Batch Mode** when:
- ✅ Processing large video files for production
- ✅ Running benchmarks to measure max throughput
- ✅ Don't need real-time preview
- ✅ Want fastest possible processing

### Use **Stream Mode (Fast)** when:
- ✅ Testing streaming code without camera
- ✅ Validating WebSocket integration
- ✅ Want streaming behavior but fast processing
- ✅ Developing/debugging streaming features

### Use **Stream Mode (Real-Time)** when:
- ✅ Demonstrating to recruiters/interviewers
- ✅ Simulating real camera for testing
- ✅ Want realistic latency/FPS metrics
- ✅ Recording demo videos for portfolio

### Use **Live Camera** when:
- ✅ Processing actual webcam/RTSP feed
- ✅ Production deployment
- ✅ Need true real-time processing

---

## Performance Comparison

Example with a 300-frame (10-second @ 30 FPS) video:

| Mode | Processing Time | Effective FPS | Output |
|------|----------------|---------------|--------|
| Batch | ~2.5 seconds | ~120 FPS | Complete video |
| Stream (Fast) | ~2.7 seconds | ~110 FPS | Complete video |
| Stream (Real-Time) | ~10 seconds | 30 FPS (limited) | Complete video |
| Webcam | Continuous | 30 FPS (camera) | Optional recording |

---

## Advanced Examples

### Process with Custom Settings

```bash
# High-quality batch processing
python src/pipeline/core.py \
    --input input.mp4 \
    --output output.mp4 \
    --model models/unet_dehazing.onnx \
    --batch-size 8 \
    --display

# Real-time demo with small batches
python src/pipeline/core.py \
    --input input.mp4 \
    --stream \
    --realtime \
    --batch-size 2 \
    --display
```

### Process First N Frames (Batch Only)

```bash
# Process only first 100 frames for quick testing
python src/pipeline/core.py \
    --input input.mp4 \
    --output output.mp4 \
    --max-frames 100 \
    --display
```

### Stream Without Display (Headless)

```bash
# Stream processing on server without GUI
python src/pipeline/core.py \
    --input input.mp4 \
    --output output.mp4 \
    --stream
```

---

## Tips for Demos

### For Resume/Portfolio Videos

Use **Real-Time Simulation** to show realistic performance:

```bash
python src/pipeline/core.py \
    --input examples/foggy_harbor.mp4 \
    --stream \
    --realtime \
    --display
```

Record your screen while running this to capture:
- ✅ Side-by-side comparison
- ✅ Real-time FPS/latency metrics
- ✅ Smooth, realistic playback
- ✅ Professional presentation

### For Technical Interviews

Prepare multiple examples:

```bash
# 1. Show batch processing speed
./demo_batch.sh

# 2. Show real-time streaming
./demo_stream.sh

# 3. Show live webcam (if available)
./demo_webcam.sh
```

---

## Troubleshooting

### "Stream ended" immediately
- Video file might be corrupted
- Check file path is correct
- Verify video codec is supported

### Processing too slow in real-time mode
- Normal! It's FPS-limited to match original video
- Use `--stream` without `--realtime` for faster processing
- Reduce batch size if GPU memory limited

### No display window
- Make sure `--display` flag is set
- Check if $DISPLAY is set (Linux/Mac)
- Try running without `--display` first

---

## Integration with Web UI

The web UI automatically uses:
- **Batch mode** for uploaded video files (fastest)
- **WebSocket streaming** for webcam (real-time)

To test WebSocket with video file, modify `src/web/app.js` to use a FileReader for streaming chunks.

---

## Summary

**Quick Reference:**

```bash
# FASTEST: Batch processing
python src/pipeline/core.py --input video.mp4 --output out.mp4

# TESTING: Stream from file (fast)
python src/pipeline/core.py --input video.mp4 --stream --output out.mp4

# DEMO: Stream from file (real-time)
python src/pipeline/core.py --input video.mp4 --stream --realtime --display

# LIVE: Webcam
python src/pipeline/core.py --input 0 --stream --display
```

Now you can test your streaming pipeline without needing a camera! 🎉
