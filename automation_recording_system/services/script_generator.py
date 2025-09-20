"""
脚本生成器模块
负责将录制的操作转换为Python脚本
"""

import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template

from ..models.recording_models import RecordedAction, ActionType, RecordingSession
from ..utils.logger import LoggerMixin
from ..utils.exceptions import ScriptGenerationError
from ..utils.config import Config


class ScriptGenerator(LoggerMixin):
    """
    脚本生成器类
    将录制的操作序列转换为可执行的Python脚本
    """
    
    def __init__(self):
        super().__init__()
        self.template_env = None
        self.default_template = "pyautogui_script.j2"
        self.setup_template_environment()
        
        self.logger.info("脚本生成器初始化完成")
    
    def setup_template_environment(self):
        """设置模板环境"""
        try:
            # 确保模板目录存在
            template_dir = Config.SCRIPT_TEMPLATE_DIR
            if not template_dir.exists():
                template_dir.mkdir(parents=True, exist_ok=True)
                self.logger.warning(f"模板目录不存在，已创建: {template_dir}")
            
            # 初始化Jinja2环境
            self.template_env = Environment(
                loader=FileSystemLoader(str(template_dir)),
                trim_blocks=True,
                lstrip_blocks=True
            )
            
            # 添加自定义过滤器
            self.template_env.filters['format_timestamp'] = self._format_timestamp
            self.template_env.filters['escape_string'] = self._escape_string
            self.template_env.filters['get_action_description'] = self._get_action_description
            self.template_env.filters['get_readable_key'] = self._get_readable_key
            
            self.logger.debug(f"模板环境设置完成，模板目录: {template_dir}")
            
        except Exception as e:
            self.logger.error(f"设置模板环境失败: {e}")
            raise ScriptGenerationError(f"无法设置模板环境: {e}")
    
    def generate_script(
        self, 
        actions: List[RecordedAction], 
        session_name: str = "无名会话",
        template_name: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        生成Python脚本
        
        Args:
            actions: 录制的操作列表
            session_name: 会话名称
            template_name: 模板名称，默认使用pyautogui模板
            **kwargs: 额外的模板参数
        
        Returns:
            str: 生成的Python脚本内容
        
        Raises:
            ScriptGenerationError: 脚本生成失败时抛出
        """
        try:
            if not actions:
                raise ScriptGenerationError("没有可用的操作数据")
            
            # 优化操作序列
            optimized_actions = self.optimize_actions(actions)
            
            # 准备模板数据
            template_data = self._prepare_template_data(
                optimized_actions, session_name, **kwargs
            )
            
            # 加载模板
            template_name = template_name or self.default_template
            template = self._load_template(template_name)
            
            # 渲染脚本
            script_content = template.render(**template_data)
            
            self.logger.info(
                f"脚本生成成功，共{len(optimized_actions)}个操作，"
                f"使用模板: {template_name}"
            )
            
            return script_content
            
        except ScriptGenerationError:
            raise
        except Exception as e:
            self.logger.error(f"脚本生成失败: {e}")
            raise ScriptGenerationError(f"脚本生成失败: {e}")
    
    def optimize_actions(self, actions: List[RecordedAction]) -> List[RecordedAction]:
        """
        优化操作序列
        
        Args:
            actions: 原始操作列表
        
        Returns:
            List[RecordedAction]: 优化后的操作列表
        """
        if not actions:
            return []
        
        optimized = []
        last_action = None
        
        for action in actions:
            # 过滤掉连续的重复操作
            if self._should_include_action(action, last_action):
                optimized.append(action)
                last_action = action
        
        # 合并连续的按键操作
        optimized = self._merge_consecutive_key_actions(optimized)
        
        # 过滤掉过短的间隔
        optimized = self._filter_short_intervals(optimized)
        
        self.logger.debug(
            f"操作优化完成，从 {len(actions)} 个减少到 {len(optimized)} 个"
        )
        
        return optimized
    
    def _should_include_action(self, current: RecordedAction, last: Optional[RecordedAction]) -> bool:
        """判断是否应该包含当前操作"""
        if last is None:
            return True
        
        # 过滤掉key_release事件（只保留key_press）
        if current.action_type == ActionType.KEY_RELEASE:
            return False
        
        # 过滤掉连续的相同点击
        if (
            current.action_type == ActionType.MOUSE_CLICK and
            last.action_type == ActionType.MOUSE_CLICK and
            current.x_coordinate == last.x_coordinate and
            current.y_coordinate == last.y_coordinate and
            current.button == last.button and
            (current.timestamp - last.timestamp) < 0.5  # 0.5秒内的重复点击
        ):
            return False
        
        return True
    
    def _merge_consecutive_key_actions(self, actions: List[RecordedAction]) -> List[RecordedAction]:
        """合并连续的按键操作"""
        if not actions:
            return []
        
        merged = []
        text_buffer = ""
        last_timestamp = 0
        
        for action in actions:
            if (
                action.action_type == ActionType.KEY_PRESS and
                action.key_char and
                action.key_char.isprintable() and
                action.key_char not in [' ', '\t', '\n', '\r']
            ):
                # 用于文本输入的字符
                text_buffer += action.key_char
                last_timestamp = action.timestamp
            else:
                # 如果有缓存的文本，先输出
                if text_buffer:
                    text_action = RecordedAction(
                        action_type=ActionType.KEY_PRESS,
                        timestamp=last_timestamp,
                        key_char=text_buffer,
                        key_code=text_buffer
                    )
                    merged.append(text_action)
                    text_buffer = ""
                
                # 添加非文本操作
                merged.append(action)
        
        # 处理最后的文本缓存
        if text_buffer:
            text_action = RecordedAction(
                action_type=ActionType.KEY_PRESS,
                timestamp=last_timestamp,
                key_char=text_buffer,
                key_code=text_buffer
            )
            merged.append(text_action)
        
        return merged
    
    def _filter_short_intervals(self, actions: List[RecordedAction]) -> List[RecordedAction]:
        """过滤掉过短的操作间隔"""
        if len(actions) <= 1:
            return actions
        
        filtered = [actions[0]]
        
        for i in range(1, len(actions)):
            current = actions[i]
            last = filtered[-1]
            
            # 设置最小间隔
            min_interval = Config.MIN_ACTION_INTERVAL
            if current.timestamp - last.timestamp >= min_interval:
                filtered.append(current)
            else:
                # 对于过短的间隔，跳过当前操作
                self.logger.debug(
                    f"跳过过短间隔操作: {current.action_type.value} "
                    f"at {current.timestamp:.3f}s"
                )
        
        return filtered
    
    def _prepare_template_data(
        self, 
        actions: List[RecordedAction], 
        session_name: str,
        **kwargs
    ) -> Dict[str, Any]:
        """准备模板数据"""
        duration = actions[-1].timestamp if actions else 0
        
        template_data = {
            'generation_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'session_name': session_name,
            'duration': f"{duration:.2f}",
            'action_count': len(actions),
            'actions': actions,
            'default_pause': Config.DEFAULT_WAIT_TIME,
            'script_library': Config.DEFAULT_SCRIPT_LIBRARY,
        }
        
        # 添加额外参数
        template_data.update(kwargs)
        
        return template_data
    
    def _load_template(self, template_name: str) -> Template:
        """加载模板"""
        try:
            if self.template_env is None:
                raise ScriptGenerationError("模板环境未初始化")
            template = self.template_env.get_template(template_name)
            return template
        except Exception as e:
            self.logger.error(f"加载模板失败: {template_name}, 错误: {e}")
            raise ScriptGenerationError(f"无法加载模板: {template_name}")
    
    def _format_timestamp(self, timestamp: float) -> str:
        """格式化时间戳"""
        return f"{timestamp:.3f}"
    
    def _escape_string(self, text: str) -> str:
        """转义字符串"""
        if not text:
            return ""
        return text.replace("\\", "\\\\").replace("'", "\\'")
    
    def _get_action_description(self, action: RecordedAction) -> str:
        """生成操作的中文描述"""
        try:
            if action.action_type == ActionType.MOUSE_CLICK:
                button_name = {
                    'left': '左键',
                    'right': '右键', 
                    'middle': '中键'
                }.get(action.button.value if action.button else 'left', '左键')
                return f"在坐标({action.x_coordinate}, {action.y_coordinate})处点击鼠标{button_name}"
                
            elif action.action_type == ActionType.KEY_PRESS:
                if action.key_char and action.key_char.isprintable() and len(action.key_char) == 1:
                    return f"输入字符: '{action.key_char}'"
                else:
                    key_name = self._get_readable_key(action.key_code or '')
                    return f"按下按键: {key_name}"
                    
            elif action.action_type == ActionType.KEY_RELEASE:
                key_name = self._get_readable_key(action.key_code or '')
                return f"释放按键: {key_name}"
                
            elif action.action_type == ActionType.SCROLL:
                dy = action.metadata.get('dy', 0) if action.metadata else 0
                direction = '向上' if dy > 0 else '向下'
                return f"在坐标({action.x_coordinate}, {action.y_coordinate})处{direction}滚动鼠标滚轮"
                
            else:
                return f"未知操作类型: {action.action_type.value}"
                
        except Exception as e:
            return f"操作描述生成失败: {e}"
    
    def _get_readable_key(self, key_code: str) -> str:
        """获取按键的中文名称"""
        key_mapping = {
            # 特殊按键
            'Key.space': '空格键',
            'Key.enter': '回车键',
            'Key.tab': 'Tab键',
            'Key.backspace': '退格键',
            'Key.delete': '删除键',
            'Key.esc': 'Esc键',
            'Key.escape': 'Esc键',
            
            # 修饰键
            'Key.shift': 'Shift键',
            'Key.shift_l': '左Shift键',
            'Key.shift_r': '右Shift键',
            'Key.ctrl': 'Ctrl键',
            'Key.ctrl_l': '左Ctrl键',
            'Key.ctrl_r': '右Ctrl键',
            'Key.alt': 'Alt键',
            'Key.alt_l': '左Alt键',
            'Key.alt_r': '右Alt键',
            'Key.cmd': 'Cmd键',
            
            # 方向键
            'Key.up': '上箭头',
            'Key.down': '下箭头',
            'Key.left': '左箭头',
            'Key.right': '右箭头',
            
            # 功能键
            'Key.f1': 'F1键',
            'Key.f2': 'F2键',
            'Key.f3': 'F3键',
            'Key.f4': 'F4键',
            'Key.f5': 'F5键',
            'Key.f6': 'F6键',
            'Key.f7': 'F7键',
            'Key.f8': 'F8键',
            'Key.f9': 'F9键',
            'Key.f10': 'F10键',
            'Key.f11': 'F11键',
            'Key.f12': 'F12键',
            
            # 数字小键盘
            'Key.num_lock': 'NumLock键',
            'Key.caps_lock': 'CapsLock键',
            'Key.scroll_lock': 'ScrollLock键',
            
            # 其他常用键
            'Key.home': 'Home键',
            'Key.end': 'End键',
            'Key.page_up': 'PageUp键',
            'Key.page_down': 'PageDown键',
            'Key.insert': 'Insert键',
            'Key.pause': 'Pause键',
            'Key.print_screen': 'PrintScreen键',
        }
        
        # 先尝试直接匹配
        if key_code in key_mapping:
            return key_mapping[key_code]
        
        # 处理带引号的字符
        if key_code.startswith("'") and key_code.endswith("'") and len(key_code) == 3:
            char = key_code[1:-1]
            if char.isalpha():
                return f"{char.upper()}键"
            elif char.isdigit():
                return f"数字{char}"
            else:
                return f"'{char}'键"
        
        # 如果是单个字符，直接返回
        if len(key_code) == 1:
            if key_code.isalpha():
                return f"{key_code.upper()}键"
            elif key_code.isdigit():
                return f"数字{key_code}"
            else:
                return f"'{key_code}'键"
        
        # 如果都不匹配，返回原始值
        return key_code or '未知按键'
    def save_script_to_file(
        self, 
        script_content: str, 
        filename: str, 
        output_dir: Optional[Path] = None
    ) -> Path:
        """
        保存脚本到文件
        
        Args:
            script_content: 脚本内容
            filename: 文件名
            output_dir: 输出目录，默认使用配置目录
        
        Returns:
            Path: 保存的文件路径
        
        Raises:
            ScriptGenerationError: 保存失败时抛出
        """
        try:
            if output_dir is None:
                output_dir = Config.DEFAULT_SCRIPTS_DIR
            
            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 确保文件名以.py结尾
            if not filename.endswith('.py'):
                filename += '.py'
            
            file_path = output_dir / filename
            
            # 写入文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(script_content)
            
            self.logger.info(f"脚本已保存到: {file_path}")
            return file_path
            
        except Exception as e:
            self.logger.error(f"保存脚本失败: {e}")
            raise ScriptGenerationError(f"无法保存脚本: {e}")
    
    def generate_and_save_script(
        self,
        actions: List[RecordedAction],
        session_name: str,
        filename: Optional[str] = None,
        output_dir: Optional[Path] = None,
        **kwargs
    ) -> Path:
        """
        生成并保存脚本
        
        Args:
            actions: 录制的操作列表
            session_name: 会话名称
            filename: 文件名，默认自动生成
            output_dir: 输出目录
            **kwargs: 额外的模板参数
        
        Returns:
            Path: 保存的文件路径
        """
        # 生成脚本内容
        script_content = self.generate_script(actions, session_name, **kwargs)
        
        # 生成文件名
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_session_name = "".join(c for c in session_name if c.isalnum() or c in (' ', '-', '_')).strip()
            filename = f"{safe_session_name}_{timestamp}.py"
        
        # 保存文件
        return self.save_script_to_file(script_content, filename, output_dir)
    
    def get_available_templates(self) -> List[str]:
        """获取可用的模板列表"""
        try:
            template_dir = Config.SCRIPT_TEMPLATE_DIR
            if not template_dir.exists():
                return []
            
            templates = []
            for file_path in template_dir.glob('*.j2'):
                templates.append(file_path.name)
            
            return sorted(templates)
            
        except Exception as e:
            self.logger.error(f"获取模板列表失败: {e}")
            return []
    
    def validate_template(self, template_name: str) -> bool:
        """验证模板是否有效"""
        try:
            template = self._load_template(template_name)
            
            # 简单的模板渲染测试
            test_data = {
                'generation_time': datetime.now().isoformat(),
                'session_name': 'test',
                'duration': '0.0',
                'action_count': 0,
                'actions': [],
                'default_pause': 0.5,
                'script_library': 'pyautogui'
            }
            
            template.render(**test_data)
            return True
            
        except Exception as e:
            self.logger.error(f"模板验证失败: {template_name}, 错误: {e}")
            return False