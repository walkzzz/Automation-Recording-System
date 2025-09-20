"""
业务逻辑服务模块
包含录制引擎、脚本生成器等核心业务逻辑
"""

from .recording_engine import RecordingEngine
from .script_generator import ScriptGenerator
from .video_recorder import VideoRecorder

__all__ = ['RecordingEngine', 'ScriptGenerator', 'VideoRecorder']