"""ClearVision AI - Real-Time Video Dehazing Pipeline"""

__version__ = "1.0.0"
__author__ = "Your Name"
__description__ = "Production-grade real-time video dehazing for maritime and aviation safety"

from .pipeline import VideoStreamPipeline
from .inference import InferenceEngine
from .models import UNet

__all__ = ['VideoStreamPipeline', 'InferenceEngine', 'UNet']
