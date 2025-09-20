"""
录制引擎模块
负责捕获鼠标和键盘操作
"""

import time
import threading
from typing import List, Optional, Callable, Dict, Any
from pynput import mouse, keyboard
from pynput.mouse import Button, Listener as MouseListener
from pynput.keyboard import Key, Listener as KeyboardListener

from ..models.recording_models import RecordedAction, ActionType, MouseButton
from ..utils.logger import LoggerMixin
from ..utils.exceptions import RecordingError
from ..utils.config import Config


class RecordingEngine(LoggerMixin):
    """
    录制引擎类
    负责监听和记录用户的鼠标键盘操作
    """
    
    def __init__(self):
        super().__init__()
        self.is_recording = False
        self.is_paused = False
        self.recorded_actions: List[RecordedAction] = []
        self.start_time: Optional[float] = None
        self.pause_time: Optional[float] = None
        self.total_paused_duration = 0.0
        
        # 监听器
        self.mouse_listener: Optional[MouseListener] = None
        self.keyboard_listener: Optional[KeyboardListener] = None
        
        # 回调函数
        self.on_action_callback: Optional[Callable[[RecordedAction], None]] = None
        
        # 线程锁
        self._lock = threading.RLock()
        
        # 过滤设置
        self.min_action_interval = Config.MIN_ACTION_INTERVAL
        self.last_action_time = 0.0
        
        # 键盘状态跟踪
        self.pressed_keys: Dict[str, bool] = {}
        self.modifier_keys = {
            Key.ctrl_l, Key.ctrl_r, Key.alt_l, Key.alt_r, 
            Key.shift_l, Key.shift_r, Key.cmd
        }
        
        self.logger.info("录制引擎初始化完成")
    
    def start_recording(self) -> bool:
        """
        开始录制操作
        
        Returns:
            bool: 是否成功开始录制
        
        Raises:
            RecordingError: 录制启动失败时抛出
        """
        with self._lock:
            if self.is_recording:
                self.logger.warning("录制已在进行中")
                return False
            
            try:
                # 重置状态
                self.recorded_actions.clear()
                self.start_time = time.time()
                self.is_recording = True
                self.is_paused = False
                self.total_paused_duration = 0.0
                self.last_action_time = 0.0
                self.pressed_keys.clear()
                
                # 启动监听器
                self._start_listeners()
                
                self.logger.info("录制已开始")
                return True
                
            except Exception as e:
                self.logger.error(f"启动录制失败: {e}")
                self.is_recording = False
                raise RecordingError(f"无法启动录制: {e}")
    
    def stop_recording(self) -> List[RecordedAction]:
        """
        停止录制操作
        
        Returns:
            List[RecordedAction]: 录制的操作列表
        """
        with self._lock:
            if not self.is_recording:
                self.logger.warning("当前没有进行录制")
                return []
            
            try:
                # 停止监听器
                self._stop_listeners()
                
                # 更新状态
                self.is_recording = False
                self.is_paused = False
                
                # 记录录制结束时间
                end_time = time.time()
                total_duration = end_time - self.start_time - self.total_paused_duration
                
                self.logger.info(f"录制已停止，共录制 {len(self.recorded_actions)} 个操作，时长 {total_duration:.2f} 秒")
                
                return self.recorded_actions.copy()
                
            except Exception as e:
                self.logger.error(f"停止录制失败: {e}")
                raise RecordingError(f"无法停止录制: {e}")
    
    def pause_recording(self) -> None:
        """暂停录制"""
        with self._lock:
            if not self.is_recording or self.is_paused:
                self.logger.warning("无法暂停录制")
                return
            
            self.is_paused = True
            self.pause_time = time.time()
            self.logger.info("录制已暂停")
    
    def resume_recording(self) -> None:
        """恢复录制"""
        with self._lock:
            if not self.is_recording or not self.is_paused:
                self.logger.warning("无法恢复录制")
                return
            
            if self.pause_time:
                self.total_paused_duration += time.time() - self.pause_time
                self.pause_time = None
            
            self.is_paused = False
            self.logger.info("录制已恢复")
    
    def _start_listeners(self) -> None:
        """启动事件监听器"""
        try:
            # 启动鼠标监听器
            self.mouse_listener = MouseListener(
                on_move=self._on_mouse_move,
                on_click=self._on_mouse_click,
                on_scroll=self._on_mouse_scroll
            )
            self.mouse_listener.start()
            
            # 启动键盘监听器
            self.keyboard_listener = KeyboardListener(
                on_press=self._on_key_press,
                on_release=self._on_key_release
            )
            self.keyboard_listener.start()
            
            self.logger.debug("事件监听器启动成功")
            
        except Exception as e:
            self.logger.error(f"启动监听器失败: {e}")
            raise
    
    def _stop_listeners(self) -> None:
        """停止事件监听器"""
        try:
            if self.mouse_listener:
                self.mouse_listener.stop()
                self.mouse_listener = None
            
            if self.keyboard_listener:
                self.keyboard_listener.stop()
                self.keyboard_listener = None
            
            self.logger.debug("事件监听器已停止")
            
        except Exception as e:
            self.logger.error(f"停止监听器失败: {e}")
    
    def _get_current_timestamp(self) -> float:
        """获取当前相对时间戳"""
        if not self.start_time:
            return 0.0
        
        current_time = time.time()
        return current_time - self.start_time - self.total_paused_duration
    
    def _should_record_action(self) -> bool:
        """检查是否应该记录操作"""
        if not self.is_recording or self.is_paused:
            return False
        
        # 检查操作间隔
        current_time = time.time()
        if current_time - self.last_action_time < self.min_action_interval:
            return False
        
        self.last_action_time = current_time
        return True
    
    def _record_action(self, action: RecordedAction) -> None:
        """记录操作"""
        with self._lock:
            if not self._should_record_action():
                return
            
            # 设置时间戳
            action.timestamp = self._get_current_timestamp()
            
            # 添加到列表
            self.recorded_actions.append(action)
            
            # 触发回调
            if self.on_action_callback:
                try:
                    self.on_action_callback(action)
                except Exception as e:
                    self.logger.error(f"回调函数执行失败: {e}")
            
            self.logger.debug(f"记录操作: {action.action_type.value} at {action.timestamp:.3f}s")
    
    def _get_modifier_state(self) -> Dict[str, bool]:
        """获取当前修饰键状态"""
        return {
            'ctrl': any(self.pressed_keys.get(str(key), False) for key in [Key.ctrl_l, Key.ctrl_r]),
            'alt': any(self.pressed_keys.get(str(key), False) for key in [Key.alt_l, Key.alt_r]),
            'shift': any(self.pressed_keys.get(str(key), False) for key in [Key.shift_l, Key.shift_r]),
            'cmd': self.pressed_keys.get(str(Key.cmd), False)
        }
    
    def _on_mouse_move(self, x: int, y: int) -> None:
        """鼠标移动事件处理"""
        # 鼠标移动事件太频繁，暂时不记录普通移动
        # 可以在后续优化中添加智能过滤
        pass
    
    def _on_mouse_click(self, x: int, y: int, button: Button, pressed: bool) -> None:
        """鼠标点击事件处理"""
        if not pressed:  # 只记录按下事件
            return
        
        # 转换按钮类型
        mouse_button = None
        if button == Button.left:
            mouse_button = MouseButton.LEFT
        elif button == Button.right:
            mouse_button = MouseButton.RIGHT
        elif button == Button.middle:
            mouse_button = MouseButton.MIDDLE
        
        action = RecordedAction(
            action_type=ActionType.MOUSE_CLICK,
            timestamp=0.0,  # 将在_record_action中设置
            x_coordinate=x,
            y_coordinate=y,
            button=mouse_button,
            modifiers=self._get_modifier_state()
        )
        
        self._record_action(action)
    
    def _on_mouse_scroll(self, x: int, y: int, dx: int, dy: int) -> None:
        """鼠标滚轮事件处理"""
        action = RecordedAction(
            action_type=ActionType.SCROLL,
            timestamp=0.0,  # 将在_record_action中设置
            x_coordinate=x,
            y_coordinate=y,
            metadata={'dx': dx, 'dy': dy},
            modifiers=self._get_modifier_state()
        )
        
        self._record_action(action)
    
    def _on_key_press(self, key) -> None:
        """键盘按下事件处理"""
        key_str = str(key)
        
        # 更新按键状态
        self.pressed_keys[key_str] = True
        
        # 获取键码和字符
        key_code = None
        key_char = None
        
        if hasattr(key, 'char') and key.char:
            key_char = key.char
            key_code = key_char
        else:
            key_code = key_str
        
        action = RecordedAction(
            action_type=ActionType.KEY_PRESS,
            timestamp=0.0,  # 将在_record_action中设置
            key_code=key_code,
            key_char=key_char,
            modifiers=self._get_modifier_state()
        )
        
        self._record_action(action)
    
    def _on_key_release(self, key) -> None:
        """键盘释放事件处理"""
        key_str = str(key)
        
        # 更新按键状态
        self.pressed_keys[key_str] = False
        
        # 获取键码和字符
        key_code = None
        key_char = None
        
        if hasattr(key, 'char') and key.char:
            key_char = key.char
            key_code = key_char
        else:
            key_code = key_str
        
        action = RecordedAction(
            action_type=ActionType.KEY_RELEASE,
            timestamp=0.0,  # 将在_record_action中设置
            key_code=key_code,
            key_char=key_char,
            modifiers=self._get_modifier_state()
        )
        
        self._record_action(action)
    
    def set_action_callback(self, callback: Callable[[RecordedAction], None]) -> None:
        """设置操作回调函数"""
        self.on_action_callback = callback
    
    def get_recording_status(self) -> Dict[str, Any]:
        """获取录制状态信息"""
        with self._lock:
            current_time = time.time()
            
            status = {
                'is_recording': self.is_recording,
                'is_paused': self.is_paused,
                'action_count': len(self.recorded_actions),
                'duration': 0.0,
                'start_time': self.start_time
            }
            
            if self.start_time:
                if self.is_paused and self.pause_time:
                    # 暂停状态下计算到暂停时的时长
                    status['duration'] = self.pause_time - self.start_time - self.total_paused_duration
                else:
                    # 正常状态下计算当前时长
                    status['duration'] = current_time - self.start_time - self.total_paused_duration
            
            return status
    
    def clear_recorded_actions(self) -> None:
        """清空已录制的操作"""
        with self._lock:
            self.recorded_actions.clear()
            self.logger.info("已清空录制的操作")
    
    def __del__(self):
        """析构函数，确保资源清理"""
        try:
            if self.is_recording:
                self._stop_listeners()
        except Exception:
            pass