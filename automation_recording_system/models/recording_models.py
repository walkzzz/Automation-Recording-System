"""
录制相关的数据模型
定义录制操作和录制会话的数据结构
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class ActionType(Enum):
    """操作类型枚举"""
    MOUSE_CLICK = "mouse_click"
    MOUSE_MOVE = "mouse_move"
    MOUSE_DRAG = "mouse_drag"
    KEY_PRESS = "key_press"
    KEY_RELEASE = "key_release"
    SCROLL = "scroll"


class MouseButton(Enum):
    """鼠标按键枚举"""
    LEFT = "left"
    RIGHT = "right"
    MIDDLE = "middle"


@dataclass
class RecordedAction:
    """
    录制的操作数据类
    
    Attributes:
        action_type: 操作类型
        timestamp: 相对于录制开始的时间戳（秒）
        x_coordinate: 鼠标X坐标（可选）
        y_coordinate: 鼠标Y坐标（可选）
        button: 鼠标按键类型（可选）
        key_code: 键盘按键代码（可选）
        key_char: 键盘字符（可选）
        modifiers: 修饰键信息（可选）
        screenshot_path: 关联的截图文件路径（可选）
        metadata: 额外的元数据（可选）
    """
    action_type: ActionType
    timestamp: float
    x_coordinate: Optional[int] = None
    y_coordinate: Optional[int] = None
    button: Optional[MouseButton] = None
    key_code: Optional[str] = None
    key_char: Optional[str] = None
    modifiers: Optional[Dict[str, bool]] = None
    screenshot_path: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'action_type': self.action_type.value,
            'timestamp': self.timestamp,
            'x_coordinate': self.x_coordinate,
            'y_coordinate': self.y_coordinate,
            'button': self.button.value if self.button else None,
            'key_code': self.key_code,
            'key_char': self.key_char,
            'modifiers': self.modifiers,
            'screenshot_path': self.screenshot_path,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RecordedAction':
        """从字典创建实例"""
        return cls(
            action_type=ActionType(data['action_type']),
            timestamp=data['timestamp'],
            x_coordinate=data.get('x_coordinate'),
            y_coordinate=data.get('y_coordinate'),
            button=MouseButton(data['button']) if data.get('button') else None,
            key_code=data.get('key_code'),
            key_char=data.get('key_char'),
            modifiers=data.get('modifiers'),
            screenshot_path=data.get('screenshot_path'),
            metadata=data.get('metadata')
        )


@dataclass
class RecordingSession:
    """
    录制会话数据类
    
    Attributes:
        id: 会话唯一标识符（可选，新建时为None）
        name: 会话名称
        created_at: 创建时间
        duration: 录制时长（秒）
        action_count: 操作步骤数量
        video_path: 视频文件路径（可选）
        screenshots_path: 截图文件夹路径（可选）
        script_content: 生成的Python脚本内容
        actions: 录制的操作列表
        metadata: 额外的元数据（可选）
    """
    name: str
    created_at: datetime
    duration: int
    action_count: int
    script_content: str
    actions: List[RecordedAction]
    id: Optional[int] = None
    video_path: Optional[str] = None
    screenshots_path: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'id': self.id,
            'name': self.name,
            'created_at': self.created_at.isoformat(),
            'duration': self.duration,
            'action_count': self.action_count,
            'video_path': self.video_path,
            'screenshots_path': self.screenshots_path,
            'script_content': self.script_content,
            'actions': [action.to_dict() for action in self.actions],
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RecordingSession':
        """从字典创建实例"""
        return cls(
            id=data.get('id'),
            name=data['name'],
            created_at=datetime.fromisoformat(data['created_at']),
            duration=data['duration'],
            action_count=data['action_count'],
            video_path=data.get('video_path'),
            screenshots_path=data.get('screenshots_path'),
            script_content=data['script_content'],
            actions=[RecordedAction.from_dict(action_data) 
                    for action_data in data.get('actions', [])],
            metadata=data.get('metadata')
        )

    def add_action(self, action: RecordedAction) -> None:
        """添加操作到会话中"""
        self.actions.append(action)
        self.action_count = len(self.actions)

    def get_actions_by_type(self, action_type: ActionType) -> List[RecordedAction]:
        """根据类型获取操作列表"""
        return [action for action in self.actions if action.action_type == action_type]