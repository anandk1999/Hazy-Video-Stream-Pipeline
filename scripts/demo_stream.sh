#!/bin/bash
# Demo: Streaming from Video File with Real-Time Simulation

echo "🎥 Demo 2: Real-Time Streaming from Video File"
echo "=============================================="
echo ""
echo "This mode simulates real-time streaming by limiting FPS to match"
echo "the original video. Perfect for demos and realistic testing!"
echo ""

# Check for demo video
if [ ! -f "examples/demo_video.mp4" ]; then
    echo "⚠️  No demo video found. Please add a video to examples/demo_video.mp4"
    echo ""
    echo "You can use any hazy/foggy video file."
    exit 1
fi

mkdir -p outputs

python3 src/pipeline/core.py \
    --input examples/demo_video.mp4 \
    --output outputs/demo_stream_output.mp4 \
    --model models/unet_dehazing.onnx \
    --stream \
    --realtime \
    --batch-size 4 \
    --display

echo ""
echo "✅ Output saved to: outputs/demo_stream_output.mp4"
echo ""
echo "🎯 This is the mode to use when demoing to recruiters!"
