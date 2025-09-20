"""
主窗口模块
应用程序的主界面
"""

from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import pyqtSignal
from ..utils.logger import LoggerMixin
from ..utils.config import Config


class MainWindow(QMainWindow, LoggerMixin):
    """
    主窗口类
    应用程序的主界面容器
    """
    
    # 信号定义
    recording_started = pyqtSignal()
    recording_stopped = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.connect_signals()
        self.logger.info("主窗口初始化完成")
    
    def setup_ui(self):
        """设置用户界面"""
        self.setWindowTitle(f"{Config.APP_NAME} v{Config.APP_VERSION}")
        self.setGeometry(100, 100, *Config.DEFAULT_WINDOW_SIZE)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建工具栏布局
        toolbar_layout = QHBoxLayout()
        main_layout.addLayout(toolbar_layout)
        
        # 创建内容区域布局
        content_layout = QHBoxLayout()
        main_layout.addLayout(content_layout)
        
        # 占位符标签（实际组件将在后续任务中添加）
        from PyQt6.QtWidgets import QLabel
        placeholder_label = QLabel("主窗口界面将在后续任务中实现")
        placeholder_label.setStyleSheet("color: gray; font-size: 16px;")
        content_layout.addWidget(placeholder_label)
    
    def connect_signals(self):
        """连接信号和槽"""
        # 信号连接将在后续任务中实现
        pass
    
    def closeEvent(self, event):
        """窗口关闭事件处理"""
        self.logger.info("应用程序正在关闭")
        event.accept()