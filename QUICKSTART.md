# 🎯 Quick Start Guide

## Getting Started in 5 Minutes

### 1. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Verify installation
python -c "import torch, cv2, onnxruntime; print('✅ All dependencies installed!')"
```

### 2. (Optional) Export Your Model

If you have a trained PyTorch checkpoint:

```bash
./scripts/export_model.sh path/to/your/checkpoint.pth models/unet_dehazing.onnx
```

**Don't have a model?** No problem! The system works in demo mode for testing the pipeline.

### 3. Launch the Demo

```bash
# Start the web server
./scripts/run_demo.sh

# Or manually:
python3 -m uvicorn src.api.server:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Open the Web UI

Navigate to: **http://localhost:8000**

You can:
- Upload a video file
- Use your webcam for real-time demo
- See performance metrics
- Download processed videos

---

## Command-Line Usage

### Process a Video File

```bash
python src/pipeline/core.py \
    --input examples/hazy_video.mp4 \
    --output outputs/dehazed.mp4 \
    --model models/unet_dehazing.onnx \
    --batch-size 4 \
    --display
```

### Real-Time Webcam

```bash
python src/pipeline/core.py \
    --stream \
    --input 0 \
    --model models/unet_dehazing.onnx \
    --display
```

---

## Docker Deployment

```bash
# Build and run
docker-compose up -d

# View logs
docker-compose logs -f dehazing-api

# Stop
docker-compose down
```

---

## Troubleshooting

### CUDA Out of Memory
- Reduce `batch_size` (try 2 or 1)
- Process at lower resolution
- Use `--max-frames` to limit processing

### Slow Processing
- Ensure GPU is being used: Check `/api/v1/health`
- Increase batch size (if GPU has memory)
- Use ONNX model instead of PyTorch

### Web UI Not Loading
- Check server is running: `curl http://localhost:8000/api/v1/health`
- Try different port: `--port 8001`
- Check firewall settings

---

## Next Steps

1. **Export your trained model** for real dehazing (not demo mode)
2. **Test with your own videos** - especially hazy/foggy content
3. **Benchmark performance** on your hardware
4. **Customize the UI** to match your branding
5. **Deploy to cloud** (AWS, Azure, GCP) for production use

---

## Key Files to Customize

- `src/models/unet.py` - Modify model architecture
- `src/web/styles.css` - Update UI appearance
- `configs/default.yaml` - Change default settings
- `Dockerfile` - Adjust container configuration

---

## Support & Resources

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health
- **README**: Full documentation in README.md
- **Examples**: Check `examples/` folder for sample videos

---

Happy Dehazing! 🌊✨
