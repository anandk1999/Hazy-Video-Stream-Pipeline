#!/bin/bash
# Export PyTorch model to ONNX format

set -e

echo "🔄 PyTorch to ONNX Model Export Script"
echo "======================================="

# Check if checkpoint path is provided
if [ -z "$1" ]; then
    echo "❌ Error: No checkpoint path provided"
    echo ""
    echo "Usage: ./export_model.sh <checkpoint_path> [output_path] [input_size]"
    echo ""
    echo "Example:"
    echo "  ./export_model.sh checkpoints/best_model.pth models/unet_dehazing.onnx 256"
    exit 1
fi

CHECKPOINT_PATH="$1"
OUTPUT_PATH="${2:-/models/unet_dehazing.onnx}"
INPUT_SIZE="${3:-256}"

# Check if checkpoint exists
if [ ! -f "$CHECKPOINT_PATH" ]; then
    echo "❌ Error: Checkpoint not found: $CHECKPOINT_PATH"
    exit 1
fi

echo "📝 Configuration:"
echo "   Checkpoint: $CHECKPOINT_PATH"
echo "   Output: $OUTPUT_PATH"
echo "   Input size: ${INPUT_SIZE}x${INPUT_SIZE}"
echo ""

# Create models directory if it doesn't exist
mkdir -p models

# Run export script
echo "🚀 Starting export..."
python3.12 src/models/export.py \
    --checkpoint "$CHECKPOINT_PATH" \
    --output "$OUTPUT_PATH" \
    --size "$INPUT_SIZE" \
    --benchmark

echo ""
echo "✅ Export complete!"
echo "   Model saved to: $OUTPUT_PATH"
echo ""
echo "🔍 To test the model:"
echo "   python3 src/inference/engine.py $OUTPUT_PATH"
