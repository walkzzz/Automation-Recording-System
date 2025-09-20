"""
数据验证模块
提供数据验证和清理功能
"""

import re
from typing import Any, List, Dict, Optional, Union
from datetime import datetime
from pathlib import Path

from ..models.recording_models import RecordingSession, RecordedAction, ActionType, MouseButton
from ..models.user_settings import UserSettings
from ..utils.exceptions import DatabaseError
from ..utils.logger import LoggerMixin


class ValidationError(DatabaseError):
    """数据验证错误"""
    pass


class SessionValidator(LoggerMixin):
    """录制会话验证器"""
    
    # 会话名称的最大长度
    MAX_NAME_LENGTH = 255
    
    # 脚本内容的最大长度
    MAX_SCRIPT_LENGTH = 1024 * 1024  # 1MB
    
    # 最大录制时长（秒）
    MAX_DURATION = 24 * 3600  # 24小时
    
    # 最大操作数量
    MAX_ACTION_COUNT = 100000
    
    @classmethod
    def validate_session(cls, session: RecordingSession) -> None:
        """
        验证录制会话数据
        
        Args:
            session: 录制会话对象
        
        Raises:
            ValidationError: 验证失败时抛出
        """
        cls._validate_name(session.name)
        cls._validate_duration(session.duration)
        cls._validate_action_count(session.action_count)
        cls._validate_script_content(session.script_content)
        cls._validate_actions(session.actions)
        cls._validate_file_paths(session)
        cls._validate_metadata(session.metadata)
        cls._validate_consistency(session)
    
    @classmethod
    def validate_session_update(cls, updates: Dict[str, Any]) -> None:
        """
        验证会话更新数据
        
        Args:
            updates: 更新字典
        
        Raises:
            ValidationError: 验证失败时抛出
        """
        if 'name' in updates:
            cls._validate_name(updates['name'])
        
        if 'duration' in updates:
            cls._validate_duration(updates['duration'])
        
        if 'action_count' in updates:
            cls._validate_action_count(updates['action_count'])
        
        if 'script_content' in updates:
            cls._validate_script_content(updates['script_content'])
        
        if 'video_path' in updates:
            cls._validate_file_path(updates['video_path'], 'video')
        
        if 'screenshots_path' in updates:
            cls._validate_file_path(updates['screenshots_path'], 'directory')
        
        if 'metadata' in updates:
            cls._validate_metadata(updates['metadata'])
    
    @classmethod
    def _validate_name(cls, name: str) -> None:
        """验证会话名称"""
        if not name or not name.strip():
            raise ValidationError("会话名称不能为空")
        
        if len(name) > cls.MAX_NAME_LENGTH:
            raise ValidationError(f"会话名称长度不能超过 {cls.MAX_NAME_LENGTH} 个字符")
        
        # 检查非法字符
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*', '\\', '/']
        for char in invalid_chars:
            if char in name:
                raise ValidationError(f"会话名称不能包含字符: {char}")
    
    @classmethod
    def _validate_duration(cls, duration: int) -> None:
        """验证录制时长"""
        if duration < 0:
            raise ValidationError("录制时长不能为负数")
        
        if duration > cls.MAX_DURATION:
            raise ValidationError(f"录制时长不能超过 {cls.MAX_DURATION} 秒")
    
    @classmethod
    def _validate_action_count(cls, action_count: int) -> None:
        """验证操作数量"""
        if action_count < 0:
            raise ValidationError("操作数量不能为负数")
        
        if action_count > cls.MAX_ACTION_COUNT:
            raise ValidationError(f"操作数量不能超过 {cls.MAX_ACTION_COUNT}")
    
    @classmethod
    def _validate_script_content(cls, script_content: str) -> None:
        """验证脚本内容"""
        if not script_content:
            raise ValidationError("脚本内容不能为空")
        
        if len(script_content.encode('utf-8')) > cls.MAX_SCRIPT_LENGTH:
            raise ValidationError(f"脚本内容大小不能超过 {cls.MAX_SCRIPT_LENGTH} 字节")
    
    @classmethod
    def _validate_actions(cls, actions: List[RecordedAction]) -> None:
        """验证操作列表"""
        if not isinstance(actions, list):
            raise ValidationError("操作列表必须是列表类型")
        
        for i, action in enumerate(actions):
            try:
                cls._validate_action(action)
            except ValidationError as e:
                raise ValidationError(f"操作 {i} 验证失败: {e}")
    
    @classmethod
    def _validate_action(cls, action: RecordedAction) -> None:
        """验证单个操作"""
        # 验证时间戳
        if action.timestamp < 0:
            raise ValidationError("操作时间戳不能为负数")
        
        # 验证操作类型
        if not isinstance(action.action_type, ActionType):
            raise ValidationError("无效的操作类型")
        
        # 验证鼠标操作
        if action.action_type in [ActionType.MOUSE_CLICK, ActionType.MOUSE_MOVE, ActionType.MOUSE_DRAG]:
            if action.x_coordinate is None or action.y_coordinate is None:
                raise ValidationError("鼠标操作必须包含坐标信息")
            
            if action.x_coordinate < 0 or action.y_coordinate < 0:
                raise ValidationError("鼠标坐标不能为负数")
            
            if action.x_coordinate > 10000 or action.y_coordinate > 10000:
                raise ValidationError("鼠标坐标超出合理范围")
        
        # 验证鼠标按键
        if action.button is not None and not isinstance(action.button, MouseButton):
            raise ValidationError("无效的鼠标按键类型")
        
        # 验证键盘操作
        if action.action_type in [ActionType.KEY_PRESS, ActionType.KEY_RELEASE]:
            if not action.key_code and not action.key_char:
                raise ValidationError("键盘操作必须包含按键代码或字符")
        
        # 验证修饰键
        if action.modifiers is not None:
            if not isinstance(action.modifiers, dict):
                raise ValidationError("修饰键信息必须是字典类型")
            
            valid_modifiers = ['ctrl', 'shift', 'alt', 'cmd', 'win']
            for key in action.modifiers.keys():
                if key not in valid_modifiers:
                    raise ValidationError(f"无效的修饰键: {key}")
    
    @classmethod
    def _validate_file_paths(cls, session: RecordingSession) -> None:
        """验证文件路径"""
        if session.video_path:
            cls._validate_file_path(session.video_path, 'video')
        
        if session.screenshots_path:
            cls._validate_file_path(session.screenshots_path, 'directory')
        
        # 验证操作中的截图路径
        for i, action in enumerate(session.actions):
            if action.screenshot_path:
                try:
                    cls._validate_file_path(action.screenshot_path, 'image')
                except ValidationError as e:
                    raise ValidationError(f"操作 {i} 的截图路径无效: {e}")
    
    @classmethod
    def _validate_file_path(cls, file_path: str, file_type: str) -> None:
        """验证文件路径"""
        if not file_path or not file_path.strip():
            return  # 空路径是允许的
        
        try:
            path = Path(file_path)
        except Exception:
            raise ValidationError(f"无效的文件路径: {file_path}")
        
        # 检查路径长度
        if len(str(path)) > 500:
            raise ValidationError("文件路径长度不能超过 500 个字符")
        
        # 检查文件扩展名
        if file_type == 'video':
            valid_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.wmv']
            if path.suffix.lower() not in valid_extensions:
                raise ValidationError(f"不支持的视频文件格式: {path.suffix}")
        
        elif file_type == 'image':
            valid_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif']
            if path.suffix.lower() not in valid_extensions:
                raise ValidationError(f"不支持的图片文件格式: {path.suffix}")
    
    @classmethod
    def _validate_metadata(cls, metadata: Optional[Dict[str, Any]]) -> None:
        """验证元数据"""
        if metadata is None:
            return
        
        if not isinstance(metadata, dict):
            raise ValidationError("元数据必须是字典类型")
        
        # 检查元数据大小
        try:
            import json
            metadata_size = len(json.dumps(metadata, ensure_ascii=False).encode('utf-8'))
            if metadata_size > 64 * 1024:  # 64KB
                raise ValidationError("元数据大小不能超过 64KB")
        except (TypeError, ValueError) as e:
            raise ValidationError(f"元数据序列化失败: {e}")
    
    @classmethod
    def _validate_consistency(cls, session: RecordingSession) -> None:
        """验证数据一致性"""
        # 检查操作数量一致性
        if len(session.actions) != session.action_count:
            raise ValidationError("操作数量与实际操作列表长度不匹配")
        
        # 检查时间戳一致性
        if session.actions:
            max_timestamp = max(action.timestamp for action in session.actions)
            if max_timestamp > session.duration:
                raise ValidationError("操作时间戳超出录制时长")
        
        # 检查创建时间
        if session.created_at > datetime.now():
            raise ValidationError("创建时间不能是未来时间")


class SettingsValidator(LoggerMixin):
    """用户设置验证器"""
    
    @classmethod
    def validate_settings(cls, settings: UserSettings) -> None:
        """
        验证用户设置
        
        Args:
            settings: 用户设置对象
        
        Raises:
            ValidationError: 验证失败时抛出
        """
        cls._validate_recording_settings(settings.recording)
        cls._validate_script_settings(settings.script)
        cls._validate_storage_settings(settings.storage)
        cls._validate_ui_settings(settings.ui)
        cls._validate_hotkey_settings(settings.hotkeys)
    
    @classmethod
    def _validate_recording_settings(cls, recording) -> None:
        """验证录制设置"""
        # 验证视频帧率
        if recording.video_fps <= 0 or recording.video_fps > 120:
            raise ValidationError("视频帧率必须在 1-120 之间")
        
        # 验证视频质量
        valid_qualities = ['low', 'medium', 'high']
        if recording.video_quality not in valid_qualities:
            raise ValidationError(f"视频质量必须是: {', '.join(valid_qualities)}")
        
        # 验证布尔值
        if not isinstance(recording.audio_enabled, bool):
            raise ValidationError("音频启用设置必须是布尔值")
        
        if not isinstance(recording.screenshot_on_click, bool):
            raise ValidationError("点击截图设置必须是布尔值")
        
        if not isinstance(recording.mouse_highlight, bool):
            raise ValidationError("鼠标高亮设置必须是布尔值")
        
        if not isinstance(recording.keyboard_sound, bool):
            raise ValidationError("键盘声音设置必须是布尔值")
    
    @classmethod
    def _validate_script_settings(cls, script) -> None:
        """验证脚本设置"""
        # 验证默认库
        valid_libraries = ['pyautogui', 'selenium']
        if script.default_library not in valid_libraries:
            raise ValidationError(f"默认库必须是: {', '.join(valid_libraries)}")
        
        # 验证坐标模式
        valid_modes = ['absolute', 'relative']
        if script.coordinate_mode not in valid_modes:
            raise ValidationError(f"坐标模式必须是: {', '.join(valid_modes)}")
        
        # 验证等待时间
        if script.wait_time_between_actions < 0 or script.wait_time_between_actions > 10:
            raise ValidationError("操作间等待时间必须在 0-10 秒之间")
        
        # 验证布尔值
        if not isinstance(script.add_comments, bool):
            raise ValidationError("添加注释设置必须是布尔值")
        
        if not isinstance(script.add_error_handling, bool):
            raise ValidationError("添加错误处理设置必须是布尔值")
    
    @classmethod
    def _validate_storage_settings(cls, storage) -> None:
        """验证存储设置"""
        # 验证保存路径
        try:
            Path(storage.default_save_path)
        except Exception:
            raise ValidationError("无效的默认保存路径")
        
        # 验证存储大小限制
        if storage.max_storage_size_mb <= 0 or storage.max_storage_size_mb > 100000:
            raise ValidationError("最大存储大小必须在 1-100000 MB 之间")
        
        # 验证清理天数
        if storage.auto_cleanup_days <= 0 or storage.auto_cleanup_days > 365:
            raise ValidationError("自动清理天数必须在 1-365 天之间")
        
        # 验证布尔值
        if not isinstance(storage.auto_save, bool):
            raise ValidationError("自动保存设置必须是布尔值")
    
    @classmethod
    def _validate_ui_settings(cls, ui) -> None:
        """验证界面设置"""
        # 验证主题
        valid_themes = ['light', 'dark']
        if ui.theme not in valid_themes:
            raise ValidationError(f"主题必须是: {', '.join(valid_themes)}")
        
        # 验证语言
        valid_languages = ['zh_CN', 'en_US']
        if ui.language not in valid_languages:
            raise ValidationError(f"语言必须是: {', '.join(valid_languages)}")
        
        # 验证窗口大小
        if not isinstance(ui.window_size, (tuple, list)) or len(ui.window_size) != 2:
            raise ValidationError("窗口大小必须是包含两个元素的元组或列表")
        
        width, height = ui.window_size
        if width < 800 or width > 4000 or height < 600 or height > 3000:
            raise ValidationError("窗口大小超出合理范围")
        
        # 验证窗口位置
        if ui.window_position is not None:
            if not isinstance(ui.window_position, (tuple, list)) or len(ui.window_position) != 2:
                raise ValidationError("窗口位置必须是包含两个元素的元组或列表，或None")
        
        # 验证布尔值
        if not isinstance(ui.show_tooltips, bool):
            raise ValidationError("显示提示设置必须是布尔值")
    
    @classmethod
    def _validate_hotkey_settings(cls, hotkeys) -> None:
        """验证快捷键设置"""
        hotkey_pattern = re.compile(r'^(Ctrl\+|Shift\+|Alt\+)*(F\d+|[A-Z]|\w+)$')
        
        hotkey_fields = [
            ('start_recording', hotkeys.start_recording),
            ('stop_recording', hotkeys.stop_recording),
            ('pause_recording', hotkeys.pause_recording),
            ('take_screenshot', hotkeys.take_screenshot)
        ]
        
        for field_name, hotkey in hotkey_fields:
            if not hotkey_pattern.match(hotkey):
                raise ValidationError(f"无效的快捷键格式: {field_name} = {hotkey}")
        
        # 检查快捷键冲突
        hotkey_values = [hk[1] for hk in hotkey_fields]
        if len(set(hotkey_values)) != len(hotkey_values):
            raise ValidationError("快捷键设置存在冲突")


class DataSanitizer(LoggerMixin):
    """数据清理器"""
    
    @classmethod
    def sanitize_session(cls, session: RecordingSession) -> RecordingSession:
        """
        清理录制会话数据
        
        Args:
            session: 原始会话对象
        
        Returns:
            RecordingSession: 清理后的会话对象
        """
        # 清理名称
        clean_name = cls._sanitize_string(session.name, max_length=255)
        
        # 清理脚本内容
        clean_script = cls._sanitize_string(session.script_content, max_length=1024*1024)
        
        # 清理文件路径
        clean_video_path = cls._sanitize_file_path(session.video_path)
        clean_screenshots_path = cls._sanitize_file_path(session.screenshots_path)
        
        # 清理操作列表
        clean_actions = [cls._sanitize_action(action) for action in session.actions]
        
        # 创建清理后的会话对象
        return RecordingSession(
            id=session.id,
            name=clean_name,
            created_at=session.created_at,
            duration=session.duration,  # 不在这里修改，让验证器处理
            action_count=len(clean_actions),
            video_path=clean_video_path,
            screenshots_path=clean_screenshots_path,
            script_content=clean_script,
            actions=clean_actions,
            metadata=session.metadata
        )
    
    @classmethod
    def _sanitize_string(cls, text: str, max_length: int = None) -> str:
        """清理字符串"""
        if not text:
            return ""
        
        # 移除控制字符
        clean_text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
        
        # 限制长度
        if max_length and len(clean_text) > max_length:
            clean_text = clean_text[:max_length]
        
        return clean_text.strip()
    
    @classmethod
    def _sanitize_file_path(cls, path: str) -> Optional[str]:
        """清理文件路径"""
        if not path:
            return None
        
        try:
            # 规范化路径
            clean_path = str(Path(path).resolve())
            return clean_path if len(clean_path) <= 500 else None
        except Exception:
            return None
    
    @classmethod
    def _sanitize_action(cls, action: RecordedAction) -> RecordedAction:
        """清理操作数据"""
        # 确保时间戳非负
        clean_timestamp = max(0, action.timestamp)
        
        # 确保坐标在合理范围内
        clean_x = None
        clean_y = None
        if action.x_coordinate is not None:
            clean_x = max(0, min(10000, action.x_coordinate))
        if action.y_coordinate is not None:
            clean_y = max(0, min(10000, action.y_coordinate))
        
        # 清理截图路径
        clean_screenshot_path = cls._sanitize_file_path(action.screenshot_path)
        
        return RecordedAction(
            action_type=action.action_type,
            timestamp=clean_timestamp,
            x_coordinate=clean_x,
            y_coordinate=clean_y,
            button=action.button,
            key_code=action.key_code,
            key_char=action.key_char,
            modifiers=action.modifiers,
            screenshot_path=clean_screenshot_path,
            metadata=action.metadata
        )