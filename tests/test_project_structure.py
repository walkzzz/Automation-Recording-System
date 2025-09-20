"""
项目结构测试
验证项目结构和核心接口是否正确设置
"""

import pytest
from pathlib import Path
import sys
import os

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class TestProjectStructure:
    """测试项目结构"""
    
    def test_main_package_exists(self):
        """测试主包是否存在"""
        import automation_recording_system
        assert automation_recording_system.__version__ == "1.0.0"
    
    def test_models_package_imports(self):
        """测试模型包导入"""
        from automation_recording_system.models import RecordedAction, RecordingSession, UserSettings
        from automation_recording_system.models.recording_models import ActionType, MouseButton
        
        # 验证枚举类型
        assert ActionType.MOUSE_CLICK.value == "mouse_click"
        assert MouseButton.LEFT.value == "left"
    
    def test_services_package_imports(self):
        """测试服务包导入"""
        from automation_recording_system.services import RecordingEngine, ScriptGenerator, VideoRecorder
        
        # 验证类可以实例化
        engine = RecordingEngine()
        generator = ScriptGenerator()
        recorder = VideoRecorder()
        
        assert engine is not None
        assert generator is not None
        assert recorder is not None
    
    def test_ui_package_imports(self):
        """测试UI包导入"""
        # 跳过PyQt6相关测试，因为可能没有安装
        try:
            from automation_recording_system.ui import MainWindow, RecordingPanel, ScriptManagerPanel
        except ImportError as e:
            if "PyQt6" in str(e):
                pytest.skip("PyQt6 not installed, skipping UI tests")
            else:
                raise
    
    def test_database_package_imports(self):
        """测试数据库包导入"""
        from automation_recording_system.database import DatabaseManager, run_migrations
        
        # 验证类可以实例化
        db_manager = DatabaseManager(":memory:")
        assert db_manager is not None
    
    def test_utils_package_imports(self):
        """测试工具包导入"""
        from automation_recording_system.utils import Config
        from automation_recording_system.utils.logger import setup_logger, get_logger
        from automation_recording_system.utils.exceptions import (
            AutomationRecordingSystemError,
            RecordingError,
            ScriptGenerationError,
            DatabaseError,
            VideoRecordingError
        )
        
        # 验证配置类
        assert Config.APP_NAME == "Automation Recording System"
        assert Config.APP_VERSION == "1.0.0"
        
        # 验证日志功能
        logger = get_logger("test")
        assert logger is not None
    
    def test_data_models_functionality(self):
        """测试数据模型功能"""
        from automation_recording_system.models.recording_models import (
            RecordedAction, RecordingSession, ActionType, MouseButton
        )
        from datetime import datetime
        
        # 测试RecordedAction
        action = RecordedAction(
            action_type=ActionType.MOUSE_CLICK,
            timestamp=1.0,
            x_coordinate=100,
            y_coordinate=200,
            button=MouseButton.LEFT
        )
        
        # 测试序列化
        action_dict = action.to_dict()
        assert action_dict['action_type'] == 'mouse_click'
        assert action_dict['x_coordinate'] == 100
        
        # 测试反序列化
        restored_action = RecordedAction.from_dict(action_dict)
        assert restored_action.action_type == ActionType.MOUSE_CLICK
        assert restored_action.x_coordinate == 100
        
        # 测试RecordingSession
        session = RecordingSession(
            name="测试会话",
            created_at=datetime.now(),
            duration=60,
            action_count=1,
            script_content="# 测试脚本",
            actions=[action]
        )
        
        assert session.name == "测试会话"
        assert len(session.actions) == 1
        
        # 测试添加操作
        session.add_action(action)
        assert session.action_count == 2
    
    def test_user_settings_functionality(self):
        """测试用户设置功能"""
        from automation_recording_system.models.user_settings import UserSettings
        
        # 测试默认设置
        settings = UserSettings()
        assert settings.recording.video_fps == 30
        assert settings.script.default_library == "pyautogui"
        
        # 测试设置更新
        settings.update_setting("recording", "video_fps", 60)
        assert settings.recording.video_fps == 60
        
        # 测试获取设置
        fps = settings.get_setting("recording", "video_fps")
        assert fps == 60
        
        # 测试序列化
        settings_dict = settings.to_dict()
        assert settings_dict['recording']['video_fps'] == 60
        
        # 测试反序列化
        restored_settings = UserSettings.from_dict(settings_dict)
        assert restored_settings.recording.video_fps == 60
    
    def test_config_functionality(self):
        """测试配置功能"""
        from automation_recording_system.utils.config import Config, EnvConfig
        
        # 测试默认配置
        assert Config.DEFAULT_VIDEO_FPS == 30
        assert Config.MAX_RECORDING_DURATION == 3600
        
        # 测试路径配置
        assert Config.DEFAULT_DATA_DIR.name == ".automation_recording_system"
        
        # 测试文件格式支持
        video_formats = Config.get_supported_video_formats()
        assert ".mp4" in video_formats
        
        image_formats = Config.get_supported_image_formats()
        assert ".png" in image_formats
        
        # 测试文件大小限制
        video_limit = Config.get_max_file_size_mb("video")
        assert video_limit > 0


if __name__ == "__main__":
    pytest.main([__file__])