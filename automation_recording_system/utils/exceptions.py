"""
自定义异常类
定义系统中使用的各种异常类型
"""


class AutomationRecordingSystemError(Exception):
    """系统基础异常类"""
    pass


class RecordingError(AutomationRecordingSystemError):
    """录制过程中的错误"""
    pass


class RecordingPermissionError(RecordingError):
    """录制权限不足错误"""
    pass


class RecordingDeviceError(RecordingError):
    """录制设备占用或不可用错误"""
    pass


class RecordingStorageError(RecordingError):
    """录制存储空间不足错误"""
    pass


class ScriptGenerationError(AutomationRecordingSystemError):
    """脚本生成错误"""
    pass


class ScriptTemplateError(ScriptGenerationError):
    """脚本模板错误"""
    pass


class ScriptExecutionError(AutomationRecordingSystemError):
    """脚本执行错误"""
    pass


class ScriptSyntaxError(ScriptExecutionError):
    """脚本语法错误"""
    pass


class ScriptRuntimeError(ScriptExecutionError):
    """脚本运行时错误"""
    pass


class DatabaseError(AutomationRecordingSystemError):
    """数据库操作错误"""
    pass


class DatabaseConnectionError(DatabaseError):
    """数据库连接错误"""
    pass


class DatabaseCorruptionError(DatabaseError):
    """数据库损坏错误"""
    pass


class VideoRecordingError(AutomationRecordingSystemError):
    """视频录制错误"""
    pass


class VideoEncodingError(VideoRecordingError):
    """视频编码错误"""
    pass


class VideoStorageError(VideoRecordingError):
    """视频存储错误"""
    pass


class ConfigurationError(AutomationRecordingSystemError):
    """配置错误"""
    pass


class SettingsError(ConfigurationError):
    """设置相关错误"""
    pass


class UIError(AutomationRecordingSystemError):
    """用户界面错误"""
    pass