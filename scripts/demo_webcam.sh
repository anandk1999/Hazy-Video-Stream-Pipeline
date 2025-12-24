#!/bin/bash
# Demo: Live Webcam Streaming

echo "📹 Demo 3: Live Webcam Streaming"
echo "================================"
echo ""
echo "This mode processes your webcam feed in real-time."
echo "Press 'Q' to stop the stream."
echo ""

mkdir -p outputs

python3 src/pipeline/core.py \
    --input 0 \
    --output outputs/demo_webcam_output.mp4 \
    --model models/unet_dehazing.onnx \
    --stream \
    --batch-size 2 \
    --display

echo ""
echo "✅ Output saved to: outputs/demo_webcam_output.mp4"
