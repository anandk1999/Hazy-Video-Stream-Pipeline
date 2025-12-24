#!/bin/bash
# Run demo server with sample video

set -e

echo "🎬 ClearVision AI Demo Launcher"
echo "================================"
echo ""

# Check if model exists
if [ ! -f "models/unet_dehazing.onnx" ]; then
    echo "⚠️  Warning: No ONNX model found at models/unet_dehazing.onnx"
    echo "   Running in DEMO MODE (passthrough)"
    echo ""
    echo "   To use your trained model:"
    echo "   1. Export model: ./scripts/export_model.sh <checkpoint.pth>"
    echo "   2. Re-run this demo"
    echo ""
fi

echo "🚀 Starting API server..."
echo "   API: http://localhost:8000"
echo "   Web UI: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

# Start server
python3.12 -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload
