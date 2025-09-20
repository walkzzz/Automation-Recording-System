"""
脚本管理面板模块
管理和组织自动化脚本
"""

import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter,
    QTextEdit, QGroupBox, QLineEdit, QComboBox, QMessageBox,
    QProgressBar, QSpacerItem, QSizePolicy, QMenu, QFileDialog,
    QCheckBox, QSpinBox, QFormLayout
)
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QThread, pyqtSlot
from PyQt6.QtGui import QFont, QIcon, QAction, QCursor

from ..database.data_access import DataAccessLayer
from ..services.script_generator import ScriptGenerator
from ..utils.logger import LoggerMixin
from ..utils.config import Config
from ..utils.exceptions import ScriptGenerationError, DatabaseError


class ScriptExecutionThread(QThread):
    """脚本执行线程"""
    
    execution_finished = pyqtSignal(int, str)  # exit_code, output
    execution_error = pyqtSignal(str)
    
    def __init__(self, script_path: str):
        super().__init__()
        self.script_path = script_path
        self.process = None
    
    def run(self):
        try:
            # 执行脚本
            self.process = subprocess.Popen(
                ["python", self.script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=Path(self.script_path).parent
            )
            
            output, _ = self.process.communicate()
            exit_code = self.process.returncode
            
            self.execution_finished.emit(exit_code, output)
            
        except Exception as e:
            self.execution_error.emit(str(e))
    
    def stop(self):
        if self.process:
            self.process.terminate()


class ScriptManagerPanel(QWidget, LoggerMixin):
    """
    脚本管理面板类
    提供脚本管理和执行功能的界面组件
    """
    
    # 信号定义
    script_executed = pyqtSignal(str, int)  # script_path, exit_code
    script_generated = pyqtSignal(str)  # script_path
    
    def __init__(self):
        super().__init__()
        
        # 初始化数据访问层
        self.data_access = DataAccessLayer()
        
        # 初始化脚本生成器
        self.script_generator = ScriptGenerator()
        
        # 执行线程
        self.execution_thread: Optional[ScriptExecutionThread] = None
        
        # 当前选中的会话
        self.current_session = None
        self.current_session_id = None
        
        # 初始化界面
        self.setup_ui()
        self.connect_signals()
        
        # 加载数据
        self.refresh_sessions()
        
        self.logger.info("脚本管理面板初始化完成")
    
    def setup_ui(self):
        """设置用户界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # 标题
        title_label = QLabel("脚本管理")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)
        
        # 会话列表
        sessions_group = QGroupBox("录制会话")
        sessions_layout = QVBoxLayout(sessions_group)
        
        self.sessions_table = QTableWidget()
        self.sessions_table.setColumnCount(4)
        self.sessions_table.setHorizontalHeaderLabels([
            "名称", "创建时间", "时长(秒)", "操作数"
        ])
        
        header = self.sessions_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        
        self.sessions_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.sessions_table.itemSelectionChanged.connect(self.on_session_selected)
        
        sessions_layout.addWidget(self.sessions_table)
        main_layout.addWidget(sessions_group)
        
        # 操作按钮
        buttons_layout = QHBoxLayout()
        
        self.refresh_button = QPushButton("刷新")
        self.refresh_button.clicked.connect(self.refresh_sessions)
        buttons_layout.addWidget(self.refresh_button)
        
        self.generate_button = QPushButton("生成脚本")
        self.generate_button.clicked.connect(self.generate_script)
        self.generate_button.setEnabled(False)
        buttons_layout.addWidget(self.generate_button)
        
        self.view_button = QPushButton("查看脚本")
        self.view_button.clicked.connect(self.view_script)
        self.view_button.setEnabled(False)
        buttons_layout.addWidget(self.view_button)
        
        buttons_layout.addStretch()
        main_layout.addLayout(buttons_layout)
        
        # 状态显示
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        main_layout.addWidget(self.status_label)
    
    def connect_signals(self):
        """连接信号和槽"""
        pass
    
    def refresh_sessions(self):
        """刷新会话列表"""
        try:
            sessions = self.data_access.sessions.list_sessions(limit=100)
            
            self.sessions_table.setRowCount(len(sessions))
            
            for row, session in enumerate(sessions):
                # 名称
                name_item = QTableWidgetItem(session['name'])
                name_item.setData(Qt.ItemDataRole.UserRole, session['id'])
                self.sessions_table.setItem(row, 0, name_item)
                
                # 创建时间
                created_time = datetime.fromisoformat(session['created_at'])
                time_item = QTableWidgetItem(created_time.strftime('%Y-%m-%d %H:%M'))
                self.sessions_table.setItem(row, 1, time_item)
                
                # 时长
                duration_item = QTableWidgetItem(str(session['duration']))
                self.sessions_table.setItem(row, 2, duration_item)
                
                # 操作数
                actions_item = QTableWidgetItem(str(session['action_count']))
                self.sessions_table.setItem(row, 3, actions_item)
            
            self.status_label.setText(f"共 {len(sessions)} 个会话")
            self.logger.info(f"已加载 {len(sessions)} 个录制会话")
            
        except Exception as e:
            self.logger.error(f"刷新会话列表失败: {e}")
            QMessageBox.warning(self, "错误", f"加载会话列表失败: {e}")
    
    def on_session_selected(self):
        """会话选择事件处理"""
        current_row = self.sessions_table.currentRow()
        if current_row >= 0:
            name_item = self.sessions_table.item(current_row, 0)
            if name_item:
                self.current_session_id = name_item.data(Qt.ItemDataRole.UserRole)
                self.generate_button.setEnabled(True)
                self.logger.debug(f"选中会话 ID: {self.current_session_id}")
        else:
            self.current_session_id = None
            self.generate_button.setEnabled(False)
            self.view_button.setEnabled(False)
    
    def generate_script(self):
        """生成脚本"""
        if not self.current_session_id:
            return
        
        try:
            # 获取会话数据
            session = self.data_access.sessions.get_session(self.current_session_id)
            if not session:
                QMessageBox.warning(self, "错误", "找不到指定的会话")
                return
            
            # 生成脚本
            script_path = self.script_generator.generate_and_save_script(
                session.actions,
                session.name
            )
            
            # 更新数据库中的脚本内容
            with open(script_path, 'r', encoding='utf-8') as f:
                script_content = f.read()
            
            self.data_access.sessions.update_session(
                self.current_session_id,
                script_content=script_content
            )
            
            self.view_button.setEnabled(True)
            self.status_label.setText(f"脚本已生成: {script_path.name}")
            
            QMessageBox.information(self, "成功", f"脚本已生成并保存到:\n{script_path}")
            
            self.script_generated.emit(str(script_path))
            self.logger.info(f"脚本生成成功: {script_path}")
            
        except Exception as e:
            self.logger.error(f"生成脚本失败: {e}")
            QMessageBox.critical(self, "错误", f"生成脚本失败: {e}")
    
    def view_script(self):
        """查看脚本"""
        if not self.current_session_id:
            return
        
        try:
            session = self.data_access.sessions.get_session(self.current_session_id)
            if not session or not session.script_content:
                QMessageBox.warning(self, "错误", "该会话尚未生成脚本")
                return
            
            # 显示脚本内容对话框
            dialog = QMessageBox(self)
            dialog.setWindowTitle(f"脚本内容 - {session.name}")
            dialog.setText("脚本内容:")
            dialog.setDetailedText(session.script_content)
            dialog.exec()
            
        except Exception as e:
            self.logger.error(f"查看脚本失败: {e}")
            QMessageBox.critical(self, "错误", f"查看脚本失败: {e}")