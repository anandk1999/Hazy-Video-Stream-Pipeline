#!/bin/bash
# Demo: Batch Processing (Fastest)

echo "🎬 Demo 1: Batch Processing Mode"
echo "=================================="
echo ""
echo "This mode processes the video as fast as possible."
echo "Perfect for production use and benchmarking."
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
    --output outputs/demo_batch_output.mp4 \
    --model models/unet_dehazing.onnx \
    --batch-size 8 \
    --display

echo ""
echo "✅ Output saved to: outputs/demo_batch_output.mp4"
