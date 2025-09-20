"""
用户设置数据模型
定义系统配置和用户偏好设置的数据结构
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from pathlib import Path
import json


@dataclass
class RecordingSettings:
    """录制相关设置"""
    video_fps: int = 30
    video_quality: str = "medium"  # low, medium, high
    audio_enabled: bool = True
    screenshot_on_click: bool = True
    mouse_highlight: bool = True
    keyboard_sound: bool = False


@dataclass
class ScriptSettings:
    """脚本生成相关设置"""
    default_library: str = "pyautogui"  # pyautogui, selenium
    add_comments: bool = True
    add_error_handling: bool = True
    coordinate_mode: str = "absolute"  # absolute, relative
    wait_time_between_actions: float = 0.5


@dataclass
class StorageSettings:
    """存储相关设置"""
    default_save_path: str = "./recordings"
    auto_save: bool = True
    max_storage_size_mb: int = 1000
    auto_cleanup_days: int = 30


@dataclass
class UISettings:
    """界面相关设置"""
    theme: str = "light"  # light, dark
    language: str = "zh_CN"  # zh_CN, en_US
    window_size: tuple = (1200, 800)
    window_position: Optional[tuple] = None
    show_tooltips: bool = True


@dataclass
class HotkeySettings:
    """快捷键设置"""
    start_recording: str = "Ctrl+F1"
    stop_recording: str = "Ctrl+F2"
    pause_recording: str = "Ctrl+F3"
    take_screenshot: str = "Ctrl+F4"


@dataclass
class UserSettings:
    """
    用户设置主类
    包含所有用户可配置的设置项
    """
    recording: RecordingSettings = field(default_factory=RecordingSettings)
    script: ScriptSettings = field(default_factory=ScriptSettings)
    storage: StorageSettings = field(default_factory=StorageSettings)
    ui: UISettings = field(default_factory=UISettings)
    hotkeys: HotkeySettings = field(default_factory=HotkeySettings)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'recording': {
                'video_fps': self.recording.video_fps,
                'video_quality': self.recording.video_quality,
                'audio_enabled': self.recording.audio_enabled,
                'screenshot_on_click': self.recording.screenshot_on_click,
                'mouse_highlight': self.recording.mouse_highlight,
                'keyboard_sound': self.recording.keyboard_sound
            },
            'script': {
                'default_library': self.script.default_library,
                'add_comments': self.script.add_comments,
                'add_error_handling': self.script.add_error_handling,
                'coordinate_mode': self.script.coordinate_mode,
                'wait_time_between_actions': self.script.wait_time_between_actions
            },
            'storage': {
                'default_save_path': self.storage.default_save_path,
                'auto_save': self.storage.auto_save,
                'max_storage_size_mb': self.storage.max_storage_size_mb,
                'auto_cleanup_days': self.storage.auto_cleanup_days
            },
            'ui': {
                'theme': self.ui.theme,
                'language': self.ui.language,
                'window_size': self.ui.window_size,
                'window_position': self.ui.window_position,
                'show_tooltips': self.ui.show_tooltips
            },
            'hotkeys': {
                'start_recording': self.hotkeys.start_recording,
                'stop_recording': self.hotkeys.stop_recording,
                'pause_recording': self.hotkeys.pause_recording,
                'take_screenshot': self.hotkeys.take_screenshot
            }
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UserSettings':
        """从字典创建实例"""
        recording_data = data.get('recording', {})
        script_data = data.get('script', {})
        storage_data = data.get('storage', {})
        ui_data = data.get('ui', {})
        hotkeys_data = data.get('hotkeys', {})
        
        return cls(
            recording=RecordingSettings(**recording_data),
            script=ScriptSettings(**script_data),
            storage=StorageSettings(**storage_data),
            ui=UISettings(**ui_data),
            hotkeys=HotkeySettings(**hotkeys_data)
        )
    
    def save_to_file(self, file_path: str) -> None:
        """保存设置到文件"""
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_from_file(cls, file_path: str) -> 'UserSettings':
        """从文件加载设置"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls.from_dict(data)
        except (FileNotFoundError, json.JSONDecodeError):
            # 如果文件不存在或格式错误，返回默认设置
            return cls()
    
    def update_setting(self, category: str, key: str, value: Any) -> None:
        """更新单个设置项"""
        if hasattr(self, category):
            category_obj = getattr(self, category)
            if hasattr(category_obj, key):
                setattr(category_obj, key, value)
            else:
                raise ValueError(f"Setting key '{key}' not found in category '{category}'")
        else:
            raise ValueError(f"Setting category '{category}' not found")
    
    def get_setting(self, category: str, key: str) -> Any:
        """获取单个设置项的值"""
        if hasattr(self, category):
            category_obj = getattr(self, category)
            if hasattr(category_obj, key):
                return getattr(category_obj, key)
            else:
                raise ValueError(f"Setting key '{key}' not found in category '{category}'")
        else:
            raise ValueError(f"Setting category '{category}' not found")