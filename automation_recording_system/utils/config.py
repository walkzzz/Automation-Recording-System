"""
配置管理模块
处理应用程序配置和常量定义
"""

import os
from pathlib import Path
from typing import Dict, Any


class Config:
    """应用程序配置类"""
    
    # 应用程序信息
    APP_NAME = "Automation Recording System"
    APP_VERSION = "1.0.0"
    
    # 默认路径配置
    DEFAULT_DATA_DIR = Path.home() / ".automation_recording_system"
    DEFAULT_DATABASE_PATH = DEFAULT_DATA_DIR / "database.db"
    DEFAULT_RECORDINGS_DIR = DEFAULT_DATA_DIR / "recordings"
    DEFAULT_SCREENSHOTS_DIR = DEFAULT_DATA_DIR / "screenshots"
    DEFAULT_SCRIPTS_DIR = DEFAULT_DATA_DIR / "scripts"
    DEFAULT_LOGS_DIR = DEFAULT_DATA_DIR / "logs"
    DEFAULT_SETTINGS_FILE = DEFAULT_DATA_DIR / "settings.json"
    
    # 录制配置
    DEFAULT_VIDEO_FPS = 30
    DEFAULT_VIDEO_QUALITY = "medium"
    MAX_RECORDING_DURATION = 3600  # 1小时
    MIN_ACTION_INTERVAL = 0.01  # 最小操作间隔（秒）
    
    # 脚本生成配置
    SCRIPT_TEMPLATE_DIR = Path(__file__).parent.parent / "templates"
    DEFAULT_SCRIPT_LIBRARY = "pyautogui"
    DEFAULT_WAIT_TIME = 0.5
    
    # 数据库配置
    DATABASE_VERSION = 1
    MAX_DATABASE_SIZE_MB = 500
    
    # 界面配置
    DEFAULT_WINDOW_SIZE = (1200, 800)
    DEFAULT_THEME = "light"
    DEFAULT_LANGUAGE = "zh_CN"
    
    # 性能配置
    MAX_ACTIONS_PER_SESSION = 10000
    MAX_VIDEO_SIZE_MB = 100
    CLEANUP_INTERVAL_DAYS = 30
    
    @classmethod
    def ensure_directories(cls) -> None:
        """确保所有必要的目录存在"""
        directories = [
            cls.DEFAULT_DATA_DIR,
            cls.DEFAULT_RECORDINGS_DIR,
            cls.DEFAULT_SCREENSHOTS_DIR,
            cls.DEFAULT_SCRIPTS_DIR,
            cls.DEFAULT_LOGS_DIR,
            cls.SCRIPT_TEMPLATE_DIR
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_database_url(cls) -> str:
        """获取数据库连接URL"""
        return f"sqlite:///{cls.DEFAULT_DATABASE_PATH}"
    
    @classmethod
    def get_log_file_path(cls) -> Path:
        """获取日志文件路径"""
        return cls.DEFAULT_LOGS_DIR / "app.log"
    
    @classmethod
    def get_temp_dir(cls) -> Path:
        """获取临时文件目录"""
        temp_dir = cls.DEFAULT_DATA_DIR / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir
    
    @classmethod
    def is_debug_mode(cls) -> bool:
        """检查是否为调试模式"""
        return os.getenv("DEBUG", "false").lower() == "true"
    
    @classmethod
    def get_supported_video_formats(cls) -> list:
        """获取支持的视频格式列表"""
        return [".mp4", ".avi", ".mov", ".mkv"]
    
    @classmethod
    def get_supported_image_formats(cls) -> list:
        """获取支持的图片格式列表"""
        return [".png", ".jpg", ".jpeg", ".bmp", ".gif"]
    
    @classmethod
    def get_max_file_size_mb(cls, file_type: str) -> int:
        """获取不同文件类型的最大大小限制"""
        limits = {
            "video": cls.MAX_VIDEO_SIZE_MB,
            "database": cls.MAX_DATABASE_SIZE_MB,
            "screenshot": 10,  # 10MB
            "script": 1  # 1MB
        }
        return limits.get(file_type, 10)


# 环境变量配置
class EnvConfig:
    """环境变量配置"""
    
    @staticmethod
    def get_data_dir() -> Path:
        """从环境变量获取数据目录"""
        env_path = os.getenv("ARS_DATA_DIR")
        if env_path:
            return Path(env_path)
        return Config.DEFAULT_DATA_DIR
    
    @staticmethod
    def get_log_level() -> str:
        """从环境变量获取日志级别"""
        return os.getenv("ARS_LOG_LEVEL", "INFO").upper()
    
    @staticmethod
    def get_database_path() -> Path:
        """从环境变量获取数据库路径"""
        env_path = os.getenv("ARS_DATABASE_PATH")
        if env_path:
            return Path(env_path)
        return Config.DEFAULT_DATABASE_PATH