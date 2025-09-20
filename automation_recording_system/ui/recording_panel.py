"""
录制面板模块
录制控制界面组件
"""

import os
from datetime import datetime
from typing import Optional, Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QProgressBar, QGroupBox, QGridLayout, QSpacerItem, QSizePolicy,
    QTextEdit, QScrollArea, QFrame
)
from PyQt6.QtCore import pyqtSignal, QTimer, Qt, QThread, pyqtSlot
from PyQt6.QtGui import QFont, QIcon

from ..services.recording_engine import RecordingEngine
from ..models.recording_models import RecordedAction, RecordingSession
from ..database.data_access import DataAccessLayer
from ..utils.logger import LoggerMixin
from ..utils.config import Config
from ..utils.exceptions import RecordingError


class RecordingPanel(QWidget, LoggerMixin):
    """
    录制面板类
    提供录制控制功能的界面组件
    """
    
    # 信号定义
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal(dict)  # 传递录制数据
    recording_paused = pyqtSignal()
    recording_resumed = pyqtSignal()
    action_recorded = pyqtSignal(RecordedAction)  # 新录制的操作
    
    def __init__(self):
        super().__init__()
        
        # 初始化录制引擎
        self.recording_engine = RecordingEngine()
        self.recording_engine.set_action_callback(self._on_action_recorded)
        
        # 初始化数据访问层
        self.data_access = DataAccessLayer()
        
        # 状态变量
        self.is_recording = False
        self.is_paused = False
        self.start_time: Optional[datetime] = None
        self.action_count = 0
        
        # 定时器
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self._update_status_display)
        
        # 初始化界面
        self.setup_ui()
        self.connect_signals()
        self.update_button_states()
        
        self.logger.info("录制面板初始化完成")
    
    def setup_ui(self):
        """设置用户界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 标题
        title_label = QLabel("操作录制")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 控制按钮组
        control_group = self._create_control_group()
        main_layout.addWidget(control_group)
        
        # 状态显示组
        status_group = self._create_status_group()
        main_layout.addWidget(status_group)
        
        # 录制日志组
        log_group = self._create_log_group()
        main_layout.addWidget(log_group)
        
        # 添加弹性空间
        main_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
    
    def connect_signals(self):
        """连接信号和槽"""
        self.start_button.clicked.connect(self.start_recording)
        self.pause_button.clicked.connect(self.toggle_pause)
        self.stop_button.clicked.connect(self.stop_recording)
        self.clear_button.clicked.connect(self.clear_recording)
    
    def _create_control_group(self) -> QGroupBox:
        """创建控制按钮组"""
        group = QGroupBox("录制控制")
        layout = QGridLayout(group)
        layout.setSpacing(10)
        
        # 开始录制按钮
        self.start_button = QPushButton("开始录制 (F9)")
        self.start_button.setMinimumHeight(40)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        layout.addWidget(self.start_button, 0, 0)
        
        # 暂停/恢复按钮
        self.pause_button = QPushButton("暂停录制 (F11)")
        self.pause_button.setMinimumHeight(40)
        self.pause_button.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e68900;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        layout.addWidget(self.pause_button, 0, 1)
        
        # 停止录制按钮
        self.stop_button = QPushButton("停止录制 (F10)")
        self.stop_button.setMinimumHeight(40)
        self.stop_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        layout.addWidget(self.stop_button, 1, 0)
        
        # 清空按钮
        self.clear_button = QPushButton("清空录制")
        self.clear_button.setMinimumHeight(40)
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #9E9E9E;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #757575;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        layout.addWidget(self.clear_button, 1, 1)
        
        return group
    
    def _create_status_group(self) -> QGroupBox:
        """创建状态显示组"""
        group = QGroupBox("录制状态")
        layout = QGridLayout(group)
        layout.setSpacing(10)
        
        # 录制状态
        layout.addWidget(QLabel("当前状态:"), 0, 0)
        self.status_label = QLabel("未开始")
        self.status_label.setStyleSheet("color: #666; font-weight: bold;")
        layout.addWidget(self.status_label, 0, 1)
        
        # 录制时长
        layout.addWidget(QLabel("录制时长:"), 1, 0)
        self.duration_label = QLabel("00:00:00")
        self.duration_label.setStyleSheet("color: #2196F3; font-weight: bold; font-family: monospace;")
        layout.addWidget(self.duration_label, 1, 1)
        
        # 操作数量
        layout.addWidget(QLabel("操作数量:"), 2, 0)
        self.action_count_label = QLabel("0")
        self.action_count_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        layout.addWidget(self.action_count_label, 2, 1)
        
        # 录制进度
        layout.addWidget(QLabel("录制进度:"), 3, 0)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(Config.MAX_RECORDING_DURATION)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar, 3, 1)
        
        return group
    
    def _create_log_group(self) -> QGroupBox:
        """创建录制日志组"""
        group = QGroupBox("录制日志")
        layout = QVBoxLayout(group)
        
        # 日志显示区域
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(150)
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #f5f5f5;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 5px;
                font-family: monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(self.log_text)
        
        return group
    
    def start_recording(self):
        """开始录制"""
        try:
            if self.is_recording:
                self.logger.warning("录制已在进行中")
                return
            
            # 启动录制引擎
            success = self.recording_engine.start_recording()
            if not success:
                self.add_log("录制启动失败")
                return
            
            # 更新状态
            self.is_recording = True
            self.is_paused = False
            self.start_time = datetime.now()
            self.action_count = 0
            
            # 启动状态更新定时器
            self.status_timer.start(100)  # 100ms更新一次
            
            # 更新界面
            self.update_button_states()
            self.add_log("录制已开始")
            
            # 发出信号
            self.recording_started.emit()
            
            self.logger.info("录制已开始")
            
        except RecordingError as e:
            self.add_log(f"录制失败: {e}")
            self.logger.error(f"录制失败: {e}")
        except Exception as e:
            self.add_log(f"未知错误: {e}")
            self.logger.error(f"未知错误: {e}")
    
    def stop_recording(self):
        """停止录制"""
        try:
            if not self.is_recording:
                self.logger.warning("当前没有进行录制")
                return
            
            # 停止录制引擎
            recorded_actions = self.recording_engine.stop_recording()
            
            # 停止定时器
            self.status_timer.stop()
            
            # 计算录制时长
            end_time = datetime.now()
            duration = (end_time - self.start_time).total_seconds() if self.start_time else 0
            
            # 更新状态
            self.is_recording = False
            self.is_paused = False
            
            # 更新界面
            self.update_button_states()
            self.add_log(f"录制已停止，共录制 {len(recorded_actions)} 个操作")
            
            # 自动保存到数据库
            self._save_recording_to_database(recorded_actions, duration)
            
            # 准备录制数据
            recording_data = {
                'actions': recorded_actions,
                'duration': duration,
                'action_count': len(recorded_actions),
                'start_time': self.start_time,
                'end_time': end_time
            }
            
            # 发出信号
            self.recording_stopped.emit(recording_data)
            
            self.logger.info(f"录制已停止，共录制 {len(recorded_actions)} 个操作")
            
        except Exception as e:
            self.add_log(f"停止录制失败: {e}")
            self.logger.error(f"停止录制失败: {e}")
    
    def toggle_pause(self):
        """切换暂停状态"""
        try:
            if not self.is_recording:
                return
            
            if self.is_paused:
                # 恢复录制
                self.recording_engine.resume_recording()
                self.is_paused = False
                self.pause_button.setText("暂停录制 (F11)")
                self.add_log("录制已恢复")
                self.recording_resumed.emit()
            else:
                # 暂停录制
                self.recording_engine.pause_recording()
                self.is_paused = True
                self.pause_button.setText("恢复录制 (F11)")
                self.add_log("录制已暂停")
                self.recording_paused.emit()
            
            self.update_button_states()
            
        except Exception as e:
            self.add_log(f"暂停/恢复失败: {e}")
            self.logger.error(f"暂停/恢复失败: {e}")
    
    def clear_recording(self):
        """清空录制"""
        try:
            if self.is_recording:
                self.add_log("请先停止录制再清空")
                return
            
            # 清空录制引擎的数据
            self.recording_engine.clear_recorded_actions()
            
            # 重置状态
            self.action_count = 0
            self.start_time = None
            
            # 更新界面
            self.action_count_label.setText("0")
            self.duration_label.setText("00:00:00")
            self.progress_bar.setValue(0)
            
            self.add_log("录制数据已清空")
            self.logger.info("录制数据已清空")
            
        except Exception as e:
            self.add_log(f"清空失败: {e}")
            self.logger.error(f"清空失败: {e}")
    
    def update_button_states(self):
        """更新按钮状态"""
        self.start_button.setEnabled(not self.is_recording)
        self.pause_button.setEnabled(self.is_recording)
        self.stop_button.setEnabled(self.is_recording)
        self.clear_button.setEnabled(not self.is_recording)
    
    def add_log(self, message: str):
        """添加日志消息"""
        current_time = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{current_time}] {message}"
        self.log_text.append(log_message)
        
        # 保持最多100条日志
        if self.log_text.document().blockCount() > 100:
            cursor = self.log_text.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.select(cursor.SelectionType.BlockUnderCursor)
            cursor.removeSelectedText()
    
    @pyqtSlot(RecordedAction)
    def _on_action_recorded(self, action: RecordedAction):
        """处理新录制的操作"""
        self.action_count += 1
        
        # 显示操作信息
        action_info = f"{action.action_type.value}"
        if action.x_coordinate is not None and action.y_coordinate is not None:
            action_info += f" at ({action.x_coordinate}, {action.y_coordinate})"
        if action.key_char:
            action_info += f" key: {action.key_char}"
        
        self.add_log(f"录制操作: {action_info}")
        
        # 发出信号
        self.action_recorded.emit(action)
    
    def _update_status_display(self):
        """更新状态显示"""
        if not self.is_recording:
            return
        
        # 更新状态文本
        if self.is_paused:
            self.status_label.setText("已暂停")
            self.status_label.setStyleSheet("color: #FF9800; font-weight: bold;")
        else:
            self.status_label.setText("正在录制")
            self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        
        # 更新时长
        if self.start_time:
            current_time = datetime.now()
            duration = (current_time - self.start_time).total_seconds()
            
            hours = int(duration // 3600)
            minutes = int((duration % 3600) // 60)
            seconds = int(duration % 60)
            
            self.duration_label.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
            
            # 更新进度条
            self.progress_bar.setValue(min(int(duration), Config.MAX_RECORDING_DURATION))
        
        # 更新操作数量
        self.action_count_label.setText(str(self.action_count))
    
    def get_recording_status(self) -> Dict[str, Any]:
        """获取录制状态"""
        return {
            'is_recording': self.is_recording,
            'is_paused': self.is_paused,
            'action_count': self.action_count,
            'start_time': self.start_time,
            'engine_status': self.recording_engine.get_recording_status()
        }
    
    def closeEvent(self, event):
        """关闭事件处理"""
        # 如果正在录制，先停止录制
        if self.is_recording:
            self.stop_recording()
        
        # 停止定时器
        if self.status_timer.isActive():
            self.status_timer.stop()
        
        event.accept()
    
    def _save_recording_to_database(self, actions: List[RecordedAction], duration: float):
        """保存录制数据到数据库"""
        try:
            if not actions:
                self.logger.warning("没有操作数据需要保存")
                return
            
            # 创建录制会话对象
            session_name = f"录制会话_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            session = RecordingSession(
                name=session_name,
                created_at=self.start_time or datetime.now(),
                duration=int(duration),
                action_count=len(actions),
                script_content="# 脚本尚未生成",
                actions=actions
            )
            
            # 保存到数据库
            session_id = self.data_access.sessions.create_session(session)
            
            self.add_log(f"录制数据已保存到数据库，ID: {session_id}")
            self.logger.info(f"录制会话已保存，名称: {session_name}, ID: {session_id}")
            
        except Exception as e:
            self.add_log(f"保存录制数据失败: {e}")
            self.logger.error(f"保存录制数据失败: {e}")