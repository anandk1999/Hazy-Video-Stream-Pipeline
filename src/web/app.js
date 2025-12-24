// Global state
let selectedFile = null;
let processingStats = null;
let webcamStream = null;
let websocket = null;
let latencyChart = null;
let latencyData = [];

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
    setupEventListeners();
    initializeChart();
});

// Initialize application
async function initializeApp() {
    console.log('🚀 Initializing ClearVision AI...');

    // Check API health
    try {
        const response = await fetch('/api/v1/health');
        const health = await response.json();

        updateStatus(health);
        console.log('✅ API health check passed', health);
    } catch (error) {
        console.error('❌ API health check failed:', error);
        updateStatusText('Offline', false);
    }
}

// Update status display
function updateStatus(health) {
    const statusText = document.getElementById('status-text');
    const statusIndicator = document.querySelector('.status-indicator');
    const gpuStatus = document.getElementById('gpu-status');

    if (health.status === 'healthy') {
        statusText.textContent = 'Online';
        statusIndicator.style.background = '#00C9A7';
        gpuStatus.textContent = health.gpu_available ? '✅ Available' : '❌ Not Available';

        if (!health.model_loaded) {
            statusText.textContent += ' (Demo Mode)';
        }
    } else {
        statusText.textContent = 'Offline';
        statusIndicator.style.background = '#FF4757';
        gpuStatus.textContent = 'Unknown';
    }
}

function updateStatusText(text, isOnline) {
    const statusText = document.getElementById('status-text');
    const statusIndicator = document.querySelector('.status-indicator');

    statusText.textContent = text;
    statusIndicator.style.background = isOnline ? '#00C9A7' : '#FF4757';
}

// Setup event listeners
function setupEventListeners() {
    // File upload
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('video-upload');

    uploadZone.addEventListener('click', () => fileInput.click());

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('drag-over');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('drag-over');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('drag-over');

        const files = e.dataTransfer.files;
        if (files.length > 0 && files[0].type.startsWith('video/')) {
            handleFileSelect(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    // Batch size slider
    const batchSizeSlider = document.getElementById('batch-size');
    const batchSizeValue = document.getElementById('batch-size-value');

    batchSizeSlider.addEventListener('input', (e) => {
        batchSizeValue.textContent = e.target.value;
    });

    // Process button
    document.getElementById('process-btn').addEventListener('click', processVideo);

    // Stream file controls
    const streamFileInput = document.getElementById('stream-video-upload');
    streamFileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleStreamFileSelect(e.target.files[0]);
        }
    });

    const streamSpeedSlider = document.getElementById('stream-speed');
    const streamSpeedValue = document.getElementById('stream-speed-value');
    streamSpeedSlider.addEventListener('input', (e) => {
        streamSpeedValue.textContent = `${parseFloat(e.target.value).toFixed(2)}x`;
    });

    document.getElementById('start-stream-btn').addEventListener('click', startVideoStream);
    document.getElementById('stop-stream-btn').addEventListener('click', stopVideoStream);

    // Webcam buttons
    document.getElementById('start-webcam-btn').addEventListener('click', startWebcam);
    document.getElementById('stop-webcam-btn').addEventListener('click', stopWebcam);
}

// Handle file selection
function handleFileSelect(file) {
    selectedFile = file;

    const uploadZone = document.getElementById('upload-zone');
    uploadZone.innerHTML = `
        <div class="upload-icon">✅</div>
        <h3>File selected: ${file.name}</h3>
        <p>Size: ${(file.size / 1024 / 1024).toFixed(2)} MB</p>
        <button class="btn btn-primary" onclick="document.getElementById('video-upload').click()">
            Change File
        </button>
    `;

    // Enable process button
    document.getElementById('process-btn').disabled = false;

    // Preview video
    const originalVideo = document.getElementById('original-video');
    originalVideo.src = URL.createObjectURL(file);

    console.log('📁 File selected:', file.name);
}

// Process video
async function processVideo() {
    if (!selectedFile) {
        alert('Please select a video file first!');
        return;
    }

    const processBtn = document.getElementById('process-btn');
    const progressContainer = document.getElementById('progress-container');
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');

    // Disable button and show progress
    processBtn.disabled = true;
    processBtn.textContent = '⚙️ Processing...';
    progressContainer.style.display = 'block';

    // Get settings
    const batchSize = document.getElementById('batch-size').value;
    const maxFrames = parseInt(document.getElementById('max-frames').value) || 0;

    try {
        // Create form data
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('batch_size', batchSize);
        if (maxFrames > 0) {
            formData.append('max_frames', maxFrames);
        }

        console.log('⚡ Starting video processing...');
        updateStatusText('Processing...', true);

        // Simulate progress (since we don't have real-time progress from backend)
        const progressInterval = setInterval(() => {
            const currentProgress = parseInt(progressFill.style.width) || 0;
            if (currentProgress < 90) {
                const newProgress = currentProgress + Math.random() * 10;
                progressFill.style.width = `${newProgress}%`;
                progressText.textContent = `Processing: ${Math.round(newProgress)}%`;
            }
        }, 1000);

        // Send request
        const response = await fetch('/api/v1/dehaze/video', {
            method: 'POST',
            body: formData
        });

        clearInterval(progressInterval);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const result = await response.json();
        console.log('✅ Processing complete:', result);

        // Update progress to 100%
        progressFill.style.width = '100%';
        progressText.textContent = 'Processing: 100%';

        // Update metrics
        processingStats = result.stats;
        updateMetrics(processingStats);

        // Show dehazed video
        const filename = result.output_path.split('/').pop();
        const dehazedVideo = document.getElementById('dehazed-video');
        dehazedVideo.src = `/api/v1/download/${filename}`;

        // Show download button
        const downloadBtn = document.getElementById('download-btn');
        downloadBtn.style.display = 'block';
        downloadBtn.onclick = () => {
            window.open(`/api/v1/download/${filename}`, '_blank');
        };

        updateStatusText('Online', true);

    } catch (error) {
        console.error('❌ Processing failed:', error);
        alert(`Processing failed: ${error.message}`);
        updateStatusText('Error', false);
    } finally {
        processBtn.disabled = false;
        processBtn.textContent = '⚡ Process Video';

        setTimeout(() => {
            progressContainer.style.display = 'none';
            progressFill.style.width = '0%';
        }, 2000);
    }
}

// Update metrics display
function updateMetrics(stats) {
    document.getElementById('metric-fps').textContent = `${stats.fps.toFixed(2)} FPS`;
    document.getElementById('metric-latency').textContent = `${stats.avg_latency_ms.toFixed(2)} ms`;
    document.getElementById('metric-frames').textContent = stats.frames_processed;

    const totalTime = stats.frames_processed / stats.fps;
    document.getElementById('metric-time').textContent = `${totalTime.toFixed(2)} s`;

    // Add to chart
    addLatencyDataPoint(stats.avg_latency_ms);
}

// Start webcam
async function startWebcam() {
    try {
        console.log('📹 Starting webcam...');

        // Get webcam stream
        webcamStream = await navigator.mediaDevices.getUserMedia({
            video: { width: 640, height: 480 }
        });

        // Setup canvases
        const inputCanvas = document.getElementById('webcam-input');
        const outputCanvas = document.getElementById('webcam-output');

        inputCanvas.style.display = 'block';
        outputCanvas.style.display = 'block';
        inputCanvas.width = 640;
        inputCanvas.height = 480;
        outputCanvas.width = 640;
        outputCanvas.height = 480;

        // Hide video players
        document.getElementById('original-video').style.display = 'none';
        document.getElementById('dehazed-video').style.display = 'none';

        // Setup video element for capture
        const videoElement = document.createElement('video');
        videoElement.srcObject = webcamStream;
        videoElement.play();

        // Setup WebSocket
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        websocket = new WebSocket(`${protocol}//${window.location.host}/ws/stream`);

        websocket.onopen = () => {
            console.log('✅ WebSocket connected');
            updateStatusText('Streaming', true);
        };

        websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);

            if (data.error) {
                console.error('WebSocket error:', data.error);
                return;
            }

            // Display dehazed frame
            const frameData = data.frame;
            const img = new Image();
            img.onload = () => {
                const ctx = outputCanvas.getContext('2d');
                ctx.drawImage(img, 0, 0, 640, 480);
            };
            img.src = `data:image/jpeg;base64,${hexToBase64(frameData)}`;

            // Update metrics
            updateMetrics({
                fps: data.fps,
                avg_latency_ms: data.latency_ms,
                frames_processed: (processingStats?.frames_processed || 0) + 1
            });
        };

        websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            updateStatusText('Error', false);
        };

        // Capture and send frames
        const inputCtx = inputCanvas.getContext('2d');

        const sendFrame = async () => {
            if (!websocket || websocket.readyState !== WebSocket.OPEN) {
                return;
            }

            // Draw current frame
            inputCtx.drawImage(videoElement, 0, 0, 640, 480);

            // Get frame data
            const blob = await new Promise(resolve => {
                inputCanvas.toBlob(resolve, 'image/jpeg', 0.85);
            });

            const arrayBuffer = await blob.arrayBuffer();
            websocket.send(arrayBuffer);

            setTimeout(sendFrame, 100); // ~10 FPS capture rate
        };

        videoElement.onloadeddata = () => {
            sendFrame();
        };

        // Update UI
        document.getElementById('start-webcam-btn').style.display = 'none';
        document.getElementById('stop-webcam-btn').style.display = 'block';

    } catch (error) {
        console.error('❌ Webcam error:', error);
        alert(`Webcam error: ${error.message}`);
    }
}

// Stop webcam
function stopWebcam() {
    console.log('⏹️  Stopping webcam...');

    // Stop stream
    if (webcamStream) {
        webcamStream.getTracks().forEach(track => track.stop());
        webcamStream = null;
    }

    // Close WebSocket
    if (websocket) {
        websocket.close();
        websocket = null;
    }

    // Hide canvases
    document.getElementById('webcam-input').style.display = 'none';
    document.getElementById('webcam-output').style.display = 'none';

    // Show video players
    document.getElementById('original-video').style.display = 'block';
    document.getElementById('dehazed-video').style.display = 'block';

    // Update UI
    document.getElementById('start-webcam-btn').style.display = 'block';
    document.getElementById('stop-webcam-btn').style.display = 'none';

    updateStatusText('Online', true);
}

// Global variables for video streaming
let streamingVideo = null;
let streamingInterval = null;
let streamFrameCount = 0;

// Handle stream file selection
function handleStreamFileSelect(file) {
    streamingVideo = file;

    const uploadZone = document.getElementById('stream-upload-zone');
    uploadZone.innerHTML = `
        <div class="upload-icon">✅</div>
        <h3>File selected: ${file.name}</h3>
        <p>Size: ${(file.size / 1024 / 1024).toFixed(2)} MB</p>
        <button class="btn btn-primary" onclick="document.getElementById('stream-video-upload').click()">
            Change File
        </button>
    `;

    // Enable start button
    document.getElementById('start-stream-btn').disabled = false;

    console.log('🎬 Stream file selected:', file.name);
}

// Start video file streaming
async function startVideoStream() {
    if (!streamingVideo) {
        alert('Please select a video file first!');
        return;
    }

    try {
        console.log('🎬 Starting video stream...');

        // Setup canvases
        const inputCanvas = document.getElementById('webcam-input');
        const outputCanvas = document.getElementById('webcam-output');

        inputCanvas.style.display = 'block';
        outputCanvas.style.display = 'block';
        inputCanvas.width = 640;
        inputCanvas.height = 480;
        outputCanvas.width = 640;
        outputCanvas.height = 480;

        // Hide video players
        document.getElementById('original-video').style.display = 'none';
        document.getElementById('dehazed-video').style.display = 'none';

        // Create video element for file playback
        const videoElement = document.createElement('video');
        videoElement.src = URL.createObjectURL(streamingVideo);
        videoElement.loop = false;
        videoElement.muted = true;

        // Get playback speed
        const playbackSpeed = parseFloat(document.getElementById('stream-speed').value);
        videoElement.playbackRate = playbackSpeed;

        // Setup WebSocket
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        websocket = new WebSocket(`${protocol}//${window.location.host}/ws/stream`);

        websocket.onopen = () => {
            console.log('✅ WebSocket connected');
            updateStatusText('Streaming Video File', true);
        };

        websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);

            if (data.error) {
                console.error('WebSocket error:', data.error);
                return;
            }

            // Display dehazed frame
            const frameData = data.frame;
            const img = new Image();
            img.onload = () => {
                const ctx = outputCanvas.getContext('2d');
                ctx.drawImage(img, 0, 0, 640, 480);
            };
            img.src = `data:image/jpeg;base64,${hexToBase64(frameData)}`;

            // Update metrics
            streamFrameCount++;
            updateMetrics({
                fps: data.fps,
                avg_latency_ms: data.latency_ms,
                frames_processed: streamFrameCount
            });
        };

        websocket.onerror = (error) => {
            console.error('WebSocket error:', error);
            updateStatusText('Error', false);
        };

        websocket.onclose = () => {
            console.log('WebSocket closed');
            stopVideoStream();
        };

        // Wait for video to be ready
        await new Promise((resolve) => {
            videoElement.onloadeddata = resolve;
        });

        // Start video playback
        await videoElement.play();

        // Capture and send frames
        const inputCtx = inputCanvas.getContext('2d');
        const frameSkip = parseInt(document.getElementById('frame-skip').value) || 0;
        let skipCounter = 0;

        const sendFrame = async () => {
            if (!websocket || websocket.readyState !== WebSocket.OPEN || videoElement.ended) {
                if (videoElement.ended) {
                    console.log('✅ Video stream complete');
                    stopVideoStream();
                }
                return;
            }

            // Skip frames if configured
            if (frameSkip > 0 && skipCounter < frameSkip) {
                skipCounter++;
                setTimeout(sendFrame, 1000 / 30); // Check at 30Hz
                return;
            }
            skipCounter = 0;

            // Draw current frame
            inputCtx.drawImage(videoElement, 0, 0, 640, 480);

            // Get frame data
            const blob = await new Promise(resolve => {
                inputCanvas.toBlob(resolve, 'image/jpeg', 0.85);
            });

            const arrayBuffer = await blob.arrayBuffer();
            websocket.send(arrayBuffer);

            // Schedule next frame (aim for ~10 FPS to match webcam)
            setTimeout(sendFrame, 100);
        };

        // Start sending frames
        sendFrame();

        // Update UI
        document.getElementById('start-stream-btn').style.display = 'none';
        document.getElementById('stop-stream-btn').style.display = 'block';

    } catch (error) {
        console.error('❌ Video stream error:', error);
        alert(`Video stream error: ${error.message}`);
        stopVideoStream();
    }
}

// Stop video streaming
function stopVideoStream() {
    console.log('⏹️  Stopping video stream...');

    // Close WebSocket
    if (websocket) {
        websocket.close();
        websocket = null;
    }

    // Reset frame count
    streamFrameCount = 0;

    // Hide canvases
    document.getElementById('webcam-input').style.display = 'none';
    document.getElementById('webcam-output').style.display = 'none';

    // Show video players
    document.getElementById('original-video').style.display = 'block';
    document.getElementById('dehazed-video').style.display = 'block';

    // Update UI
    document.getElementById('start-stream-btn').style.display = 'block';
    document.getElementById('stop-stream-btn').style.display = 'none';

    updateStatusText('Online', true);
}

// Tab switching
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    event.target.classList.add('active');

    // Update tab content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    document.getElementById(`${tabName}-tab`).classList.add('active');
}

// Initialize latency chart
function initializeChart() {
    const ctx = document.getElementById('latency-chart').getContext('2d');

    latencyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Latency (ms)',
                data: [],
                borderColor: '#667EEA',
                backgroundColor: 'rgba(102, 126, 234, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#A0AEC0' }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { color: '#A0AEC0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                },
                x: {
                    ticks: { color: '#A0AEC0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                }
            }
        }
    });
}

// Add data point to latency chart
function addLatencyDataPoint(latency) {
    if (!latencyChart) return;

    latencyData.push(latency);

    // Keep only last 20 points
    if (latencyData.length > 20) {
        latencyData.shift();
    }

    latencyChart.data.labels = latencyData.map((_, i) => i + 1);
    latencyChart.data.datasets[0].data = latencyData;
    latencyChart.update();
}

// Utility: Convert hex to base64
function hexToBase64(hexString) {
    const bytes = new Uint8Array(hexString.length / 2);
    for (let i = 0; i < hexString.length; i += 2) {
        bytes[i / 2] = parseInt(hexString.substr(i, 2), 16);
    }
    return btoa(String.fromCharCode.apply(null, bytes));
}
